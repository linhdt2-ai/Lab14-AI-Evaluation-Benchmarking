"""
Main Agent - RAG Agent sử dụng TF-IDF Retrieval + Generation.

- Agent V1: xah.io API (gpt-5.4-mini) - Baseline
- Agent V2: xah.io API (deepseek-v4-flash) - Optimized Chain-of-Thought

API key và models được cấu hình từ file .env.
"""

import asyncio
import os
import sys
from typing import List, Dict

import numpy as np
import dotenv
from openai import AsyncOpenAI
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.knowledge_base import get_documents_text, get_document_by_id

# Load .env với đường dẫn tuyệt đối an toàn trên Windows
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
dotenv.load_dotenv(dotenv_path=env_path, override=True)

# ──────────────────────────────────────────────
# API Clients (dùng chung xah.io gateway)
# ──────────────────────────────────────────────

_api_key = os.getenv("API_KEY")
_base_url = os.getenv("XAH_BASE_URL", "https://api.xah.io/v1")

if not _api_key:
    raise ValueError("API_KEY chưa được cấu hình trong file .env")

# V1 model (OpenAI-compatible)
_openai_model = os.getenv("OPENAI_AGENT_MODEL", "gpt-5.4-mini")
# V2 model (DeepSeek)
_deepseek_model = os.getenv("DEEPSEEK_AGENT_MODEL", "deepseek-v4-flash")

# Client duy nhất dùng chung cho cả 2 agent (khác nhau ở model)
_client = AsyncOpenAI(
    api_key=_api_key,
    base_url=_base_url,
)

# ──────────────────────────────────────────────
# Bảng giá ước tính (USD per 1K tokens)
# ──────────────────────────────────────────────
PRICING = {
    "gpt-4o-mini":       {"input": 0.00015, "output": 0.0006},
    "gpt-4o":            {"input": 0.0025,  "output": 0.010},
    "gpt-5.4-mini":      {"input": 0.00015, "output": 0.0006},
    "deepseek-chat":     {"input": 0.00014, "output": 0.00028},
    "deepseek-v4-flash": {"input": 0.00007, "output": 0.00014},
    "deepseek":          {"input": 0.00014, "output": 0.00028},
    "default":           {"input": 0.00015, "output": 0.0006},
}


def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    if not model:
        model = "default"
    model_lower = model.lower()
    p = PRICING["default"]
    for key, val in PRICING.items():
        if key in model_lower:
            p = val
            break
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
# Main Agent
# ──────────────────────────────────────────────
class MainAgent:
    """
    RAG Agent: TF-IDF Retrieval + LLM Generation.
    - version="v1": OpenAI API (gpt-5.4-mini) - Baseline system prompt
    - version="v2": DeepSeek API (deepseek-v4-flash) - Chain-of-Thought prompt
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
        self.client = _client  # cùng endpoint, khác model

        if version == "v2":
            self.model_name = _deepseek_model
            self.system_instruction = self.SYSTEM_PROMPT_V2
        else:
            self.model_name = _openai_model
            self.system_instruction = self.SYSTEM_PROMPT_V1

        self.retriever = TFIDFRetriever()
        print(f"[{self.name}] Sử dụng model: {self.model_name} via {_base_url}")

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

        # Step 3: Generation
        response = await self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": self.system_instruction},
                {"role": "user", "content": user_message}
            ],
            temperature=0.3,
            max_tokens=800,
        )

        answer = response.choices[0].message.content.strip()

        # Token counts từ response metadata
        prompt_tokens = response.usage.prompt_tokens if response.usage else 300
        completion_tokens = response.usage.completion_tokens if response.usage else 150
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
            print(f"Model: {agent.model_name}")
            print(f"Answer: {resp['answer'][:200]}...")
            print(f"Retrieved: {resp['retrieved_ids']}")
            print(f"Tokens: {resp['metadata']['tokens_used']} | Cost: ${resp['metadata']['cost_usd']:.5f}")

    asyncio.run(test())
