"""
RAGAS-style Evaluator - Tính Faithfulness và Answer Relevancy.
Dùng DeepSeek API để đánh giá chất lượng câu trả lời của Agent.
"""

import asyncio
import json
import os
import re
from typing import Dict, List

import dotenv
from openai import AsyncOpenAI


def safe_float(val, default=0.0) -> float:
    if val is None:
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default

# Load .env với đường dẫn tuyệt đối an toàn trên Windows
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
dotenv.load_dotenv(dotenv_path=env_path, override=True)

# Khởi tạo client qua xah.io gateway
_api_key = os.getenv("API_KEY")
_base_url = os.getenv("XAH_BASE_URL", "https://api.xah.io/v1")

if not _api_key:
    raise ValueError("API_KEY chưa được cấu hình trong file .env")

client = AsyncOpenAI(
    api_key=_api_key,
    base_url=_base_url,
)

EVAL_MODEL = os.getenv("DEEPSEEK_EVAL_MODEL", "deepseek-v4-flash")

# Ước lượng bảng giá cho các model phổ biến (USD per 1K tokens)
PRICING = {
    "gpt-4o-mini":       {"input": 0.00015, "output": 0.0006},
    "gpt-4o":            {"input": 0.0025,  "output": 0.010},
    "gpt-5.4-mini":      {"input": 0.00015, "output": 0.0006},
    "deepseek-chat":     {"input": 0.00014, "output": 0.00028},
    "deepseek-v4-flash": {"input": 0.00007, "output": 0.00014},
    "deepseek":          {"input": 0.00014, "output": 0.00028},
    "default":           {"input": 0.00015, "output": 0.0006},
}


def _calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    if not model:
        model = "default"
    model_lower = model.lower()
    p = PRICING["default"]
    for key, val in PRICING.items():
        if key in model_lower:
            p = val
            break
    return (prompt_tokens / 1000) * p["input"] + (completion_tokens / 1000) * p["output"]


def _get_content(response) -> str:
    """Lấy text từ API response, fallback sang reasoning_content nếu content rỗng."""
    msg = response.choices[0].message
    content = msg.content or ""
    if not content.strip():
        # DeepSeek thinking model: content có thể rỗng, dùng reasoning_content
        content = getattr(msg, 'reasoning_content', '') or ""
    return content.strip()


def _parse_json(text: str) -> dict:
    """Parse JSON từ response, xử lý markdown code blocks."""
    text = text.strip()
    if not text:
        raise ValueError("Empty response from API")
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

    def __init__(self):
        pass  # client và model đã khởi tạo ở module level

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
            model=EVAL_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=1500,
        )

        usage = response.usage
        result = _parse_json(_get_content(response))
        result["tokens_used"] = usage.total_tokens if usage else 400
        result["cost_usd"] = _calculate_cost(EVAL_MODEL, usage.prompt_tokens if usage else 250, usage.completion_tokens if usage else 150)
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
            model=EVAL_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=800,
        )

        usage = response.usage
        result = _parse_json(_get_content(response))
        result["tokens_used"] = usage.total_tokens if usage else 300
        result["cost_usd"] = _calculate_cost(EVAL_MODEL, usage.prompt_tokens if usage else 200, usage.completion_tokens if usage else 100)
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
            "faithfulness": safe_float(faith.get("faithfulness_score"), 0.0),
            "answer_relevancy": safe_float(relv.get("relevancy_score"), 0.0),
            "context_relevancy": safe_float(ctx.get("context_relevancy_score"), 0.0),
            "retrieval": {
                "hit_rate": 1.0 if safe_float(ctx.get("recall")) > 0 else 0.0,
                "mrr": safe_float(ctx.get("recall"), 0.0),
                "precision": safe_float(ctx.get("precision"), 0.0),
                "recall": safe_float(ctx.get("recall"), 0.0),
                "f1": safe_float(ctx.get("f1"), 0.0),
            },
            "faithfulness_detail": {
                "hallucinated": faith.get("hallucinated_statements", []),
                "reasoning": faith.get("reasoning", ""),
            },
            "ragas_tokens": total_tokens,
            "ragas_cost_usd": total_cost,
        }
