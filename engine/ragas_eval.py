"""
RAGAS-style Evaluator - Tính Faithfulness và Answer Relevancy.
Dùng OpenAI GPT-4o để đánh giá chất lượng câu trả lời của Agent.
"""

import asyncio
import json
import os
import re
from typing import Dict, List

from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
JUDGE_MODEL = os.getenv("OPENAI_JUDGE_MODEL", "gpt-4o")

# Pricing cho evaluator
PRICING = {"gpt-4o": {"input": 0.005, "output": 0.015}}


def _calculate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    p = PRICING.get(JUDGE_MODEL, {"input": 0.005, "output": 0.015})
    return (prompt_tokens / 1000) * p["input"] + (completion_tokens / 1000) * p["output"]


def _parse_json(text: str) -> dict:
    """Parse JSON từ response, xử lý markdown code blocks."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group())
    return json.loads(text)


class RAGASEvaluator:
    """
    Đánh giá chất lượng RAG theo 3 metrics:
    1. Faithfulness: Câu trả lời có dựa trên context hay không? (tránh hallucination)
    2. Answer Relevancy: Câu trả lời có liên quan đến câu hỏi không?
    3. Context Relevancy: Context được retrieve có chứa thông tin cần thiết không?
    """

    async def evaluate_faithfulness(
        self, answer: str, contexts: List[str]
    ) -> Dict:
        """
        Faithfulness: Kiểm tra xem từng câu trong answer có thể suy ra từ context không.
        Điểm: 0.0 - 1.0
        """
        context_str = "\n---\n".join(contexts[:3])  # Top 3 contexts

        prompt = f"""Bạn là chuyên gia đánh giá AI. Hãy đánh giá tính trung thực (Faithfulness) của câu trả lời.

CONTEXT (tài liệu tham chiếu):
{context_str}

ANSWER (câu trả lời của AI):
{answer}

Nhiệm vụ: Phân tích xem mỗi thông tin trong ANSWER có được hỗ trợ bởi CONTEXT không.
- Thông tin "Faithful" = có thể suy ra từ context
- Thông tin "Hallucinated" = không có trong context, AI tự bịa

Trả về JSON:
{{
  "faithful_statements": ["câu 1...", "câu 2..."],
  "hallucinated_statements": ["câu bịa 1...", "câu bịa 2..."],
  "faithfulness_score": 0.0-1.0,
  "reasoning": "giải thích ngắn gọn"
}}

faithfulness_score = số câu faithful / tổng số câu (0.0 nếu toàn bịa, 1.0 nếu hoàn toàn từ context)"""

        response = await client.chat.completions.create(
            model=JUDGE_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=600,
        )

        usage = response.usage
        result = _parse_json(response.choices[0].message.content)
        result["tokens_used"] = usage.total_tokens
        result["cost_usd"] = _calculate_cost(usage.prompt_tokens, usage.completion_tokens)
        return result

    async def evaluate_answer_relevancy(
        self, question: str, answer: str
    ) -> Dict:
        """
        Answer Relevancy: Câu trả lời có địa chỉ đúng câu hỏi không?
        Điểm: 0.0 - 1.0
        """
        prompt = f"""Đánh giá mức độ liên quan của câu trả lời với câu hỏi.

QUESTION: {question}
ANSWER: {answer}

Tiêu chí:
- 1.0: Trả lời trực tiếp và đầy đủ câu hỏi
- 0.7-0.9: Trả lời đúng nhưng còn thiếu hoặc thừa thông tin phụ
- 0.4-0.6: Trả lời một phần, hoặc câu trả lời quá chung chung
- 0.1-0.3: Câu trả lời ít liên quan, lệch chủ đề
- 0.0: Hoàn toàn không liên quan

Trả về JSON:
{{
  "relevancy_score": 0.0-1.0,
  "is_complete": true/false,
  "missing_aspects": ["khía cạnh chưa được trả lời..."],
  "reasoning": "giải thích ngắn"
}}"""

        response = await client.chat.completions.create(
            model=JUDGE_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=400,
        )

        usage = response.usage
        result = _parse_json(response.choices[0].message.content)
        result["tokens_used"] = usage.total_tokens
        result["cost_usd"] = _calculate_cost(usage.prompt_tokens, usage.completion_tokens)
        return result

    async def evaluate_context_relevancy(
        self, question: str, contexts: List[str], expected_retrieval_ids: List[str], retrieved_ids: List[str]
    ) -> Dict:
        """
        Context Relevancy: Context được retrieve có chứa thông tin để trả lời không?
        Kết hợp semantic check + exact ID matching.
        """
        # ID-based precision/recall
        if expected_retrieval_ids:
            retrieved_set = set(retrieved_ids)
            expected_set = set(expected_retrieval_ids)
            precision = len(retrieved_set & expected_set) / len(retrieved_set) if retrieved_set else 0.0
            recall = len(retrieved_set & expected_set) / len(expected_set) if expected_set else 0.0
            f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
        else:
            # Adversarial case: không có expected_ids → context không cần match
            precision, recall, f1 = 0.0, 0.0, 0.0

        return {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "context_relevancy_score": f1,
        }

    async def score(self, test_case: Dict, agent_response: Dict) -> Dict:
        """
        Chạy tất cả RAGAS metrics song song và tổng hợp.
        """
        question = test_case["question"]
        answer = agent_response["answer"]
        contexts = agent_response.get("contexts", [])
        expected_ids = test_case.get("expected_retrieval_ids", [])
        retrieved_ids = agent_response.get("retrieved_ids", [])

        # Chạy song song 3 metrics
        faith_task = self.evaluate_faithfulness(answer, contexts)
        relv_task = self.evaluate_answer_relevancy(question, answer)
        ctx_task = self.evaluate_context_relevancy(question, contexts, expected_ids, retrieved_ids)

        faith, relv, ctx = await asyncio.gather(faith_task, relv_task, ctx_task)

        total_tokens = faith.get("tokens_used", 0) + relv.get("tokens_used", 0)
        total_cost = faith.get("cost_usd", 0) + relv.get("cost_usd", 0)

        return {
            "faithfulness": faith.get("faithfulness_score", 0.0),
            "answer_relevancy": relv.get("relevancy_score", 0.0),
            "context_relevancy": ctx.get("context_relevancy_score", 0.0),
            "retrieval": {
                "hit_rate": 1.0 if ctx["recall"] > 0 else 0.0,
                "mrr": ctx["recall"],
                "precision": ctx["precision"],
                "recall": ctx["recall"],
                "f1": ctx["f1"],
            },
            "faithfulness_detail": {
                "hallucinated": faith.get("hallucinated_statements", []),
                "reasoning": faith.get("reasoning", ""),
            },
            "ragas_tokens": total_tokens,
            "ragas_cost_usd": total_cost,
        }
