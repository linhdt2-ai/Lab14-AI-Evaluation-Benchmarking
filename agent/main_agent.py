"""
Main Agent - RAG Agent sử dụng TF-IDF Retrieval + Google Gemini Generation.

V1: gemini-1.5-flash với basic system prompt
V2: gemini-1.5-flash với chain-of-thought system prompt (nâng cao reasoning)
"""

import asyncio
import os
import sys
from typing import List, Dict

import numpy as np
import google.generativeai as genai
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.knowledge_base import get_documents_text, get_document_by_id

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

GEMINI_AGENT_MODEL = os.getenv("GEMINI_AGENT_MODEL", "gemini-1.5-flash")

# Pricing (USD per 1K tokens) - Gemini 1.5 Flash
PRICING = {
    "gemini-1.5-flash": {"input": 0.000075, "output": 0.0003},
    "gemini-2.0-flash": {"input": 0.0001,   "output": 0.0004},
    "gemini-1.5-pro":   {"input": 0.0035,   "output": 0.0105},
}


def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    p = PRICING.get(model, PRICING["gemini-1.5-flash"])
    return (prompt_tokens / 1000) * p["input"] + (completion_tokens / 1000) * p["output"]


# ──────────────────────────────────────────────
# TF-IDF Retriever
# ──────────────────────────────────────────────
class TFIDFRetriever:
    def __init__(self):
        docs = get_documents_text()
        self.doc_ids = [d[0] for d in docs]
        self.doc_texts = [d[1] for d in docs]
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=5000,
            sublinear_tf=True,
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(self.doc_texts)

    def retrieve(self, query: str, top_k: int = 3) -> List[Dict]:
        """Tìm top_k documents liên quan nhất theo TF-IDF cosine similarity."""
        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
        top_indices = scores.argsort()[::-1][:top_k]

        results = []
        for idx in top_indices:
            doc_id = self.doc_ids[idx]
            doc = get_document_by_id(doc_id)
            results.append({
                "id": doc_id,
                "title": doc["title"],
                "content": doc["content"],
                "score": float(scores[idx]),
            })
        return results


# ──────────────────────────────────────────────
# Main Agent (Gemini)
# ──────────────────────────────────────────────
class MainAgent:
    """
    RAG Agent: TF-IDF Retrieval + Google Gemini Generation.
    - version="v1": Basic system prompt (baseline)
    - version="v2": Chain-of-Thought prompt (optimized)
    """

    SYSTEM_PROMPT_V1 = """Bạn là trợ lý IT Support của công ty.
Hãy trả lời câu hỏi của nhân viên dựa trên các tài liệu nội bộ được cung cấp.
Nếu không có thông tin trong tài liệu, hãy nói rõ là bạn không có thông tin về vấn đề đó."""

    SYSTEM_PROMPT_V2 = """Bạn là chuyên gia IT Support của công ty với nhiều năm kinh nghiệm.

Quy trình trả lời (Chain of Thought):
1. Xác định loại yêu cầu (thủ tục, chính sách, khắc phục lỗi, v.v.)
2. Tìm thông tin liên quan trong tài liệu được cung cấp
3. Nếu không có đủ thông tin: nói rõ và đề xuất liên hệ IT Support
4. Nếu có: trả lời đầy đủ, rõ ràng, theo từng bước nếu là hướng dẫn thủ tục
5. Kết thúc bằng gợi ý hành động tiếp theo nếu cần

Yêu cầu:
- Chỉ trả lời dựa trên context được cung cấp, KHÔNG bịa thông tin
- Ngôn ngữ chuyên nghiệp nhưng thân thiện
- Nếu câu hỏi không liên quan IT Support: lịch sự từ chối
- Nếu câu hỏi mơ hồ: đặt câu hỏi làm rõ trước khi trả lời"""

    def __init__(self, version: str = "v1"):
        self.version = version
        self.name = f"SupportAgent-{version}"
        self.model_name = GEMINI_AGENT_MODEL
        self.model = genai.GenerativeModel(
            model_name=self.model_name,
            system_instruction=(
                self.SYSTEM_PROMPT_V2 if version == "v2" else self.SYSTEM_PROMPT_V1
            ),
        )
        self.retriever = TFIDFRetriever()

    async def query(self, question: str, top_k: int = 3) -> Dict:
        """Thực hiện RAG: Retrieve → Generate."""
        # Step 1: Retrieval
        retrieved_docs = self.retriever.retrieve(question, top_k=top_k)
        retrieved_ids = [doc["id"] for doc in retrieved_docs]

        # Step 2: Build context
        context_parts = []
        for doc in retrieved_docs:
            context_parts.append(f"[{doc['id']}] {doc['title']}:\n{doc['content']}")
        context_str = "\n\n---\n\n".join(context_parts)

        user_message = f"""Tai lieu tham khao:
{context_str}

---
Cau hoi cua nhan vien: {question}

Hay tra loi dua tren cac tai lieu tren."""

        # Step 3: Generation (Gemini)
        response = await self.model.generate_content_async(
            user_message,
            generation_config=genai.types.GenerationConfig(
                temperature=0.3,
                max_output_tokens=800,
            ),
        )

        answer = response.text.strip()

        # Token counts từ Gemini
        prompt_tokens = response.usage_metadata.prompt_token_count if response.usage_metadata else 300
        completion_tokens = response.usage_metadata.candidates_token_count if response.usage_metadata else 150
        total_tokens = prompt_tokens + completion_tokens
        cost = calculate_cost(self.model_name, prompt_tokens, completion_tokens)

        return {
            "answer": answer,
            "contexts": [doc["content"] for doc in retrieved_docs],
            "retrieved_ids": retrieved_ids,
            "metadata": {
                "model": self.model_name,
                "version": self.version,
                "tokens_used": total_tokens,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "cost_usd": cost,
                "sources": [doc["title"] for doc in retrieved_docs],
            },
        }


if __name__ == "__main__":
    async def test():
        for v in ["v1", "v2"]:
            agent = MainAgent(version=v)
            resp = await agent.query("Lam the nao de doi mat khau?")
            print(f"\n=== {agent.name} ===")
            print(f"Answer: {resp['answer'][:200]}...")
            print(f"Retrieved: {resp['retrieved_ids']}")
            print(f"Tokens: {resp['metadata']['tokens_used']} | Cost: ${resp['metadata']['cost_usd']:.5f}")

    asyncio.run(test())
