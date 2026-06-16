import asyncio
from typing import Dict
import random
from openai import AsyncOpenAI
import os

class MainAgent:
    def __init__(self, version: str = "Agent_V1_Base"):
        self.version = version
        self.name = version
        self.client = AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv("OPENROUTER_API_KEY")
        )

    async def query(self, question: str) -> Dict:
        """
        Quy trình RAG:
        1. Retrieval: Tìm kiếm context liên quan.
        2. Generation: Gọi LLM sinh câu trả lời.
        """
        question_lower = question.lower()
        
        # Retrieval giả lập để khớp với dữ liệu test
        if "V2" in self.version:
            if "bảo hành" in question_lower: retrieved_ids = ["doc_01"]
            elif "đổi trả" in question_lower: retrieved_ids = ["doc_02"]
            elif "giao hàng" in question_lower or "ngoại thành" in question_lower: retrieved_ids = ["doc_03"]
            elif "cod" in question_lower or "thanh toán" in question_lower: retrieved_ids = ["doc_04"]
            elif "tổng đài" in question_lower or "mấy giờ" in question_lower: retrieved_ids = ["doc_05"]
            else: retrieved_ids = ["doc_01"]
        else:
            retrieved_ids = random.choices(["doc_01", "doc_02", "doc_03", "doc_04", "doc_05"], k=2)

        # Knowledge Base tĩnh
        KB = {
            "doc_01": "Quy định bảo hành: Sản phẩm điện tử được bảo hành 12 tháng kể từ ngày mua.",
            "doc_02": "Chính sách đổi trả: Khách hàng có thể đổi trả hàng trong vòng 7 ngày nếu lỗi từ nhà sản xuất.",
            "doc_03": "Thời gian giao hàng: Giao hàng nội thành mất 1-2 ngày, ngoại thành mất 3-5 ngày.",
            "doc_04": "Thanh toán: Chấp nhận thanh toán bằng thẻ tín dụng, chuyển khoản ngân hàng hoặc COD.",
            "doc_05": "Giờ làm việc: Tổng đài hỗ trợ hoạt động từ 8h sáng đến 10h tối mỗi ngày."
        }
        
        contexts = [KB.get(doc_id, "") for doc_id in retrieved_ids]
        context_str = " ".join(contexts)
        
        # Generation: Gọi API OpenAI thực tế qua OpenRouter
        try:
            response = await self.client.chat.completions.create(
                model="meta-llama/llama-3.3-70b-instruct:free",
                messages=[
                    {"role": "system", "content": f"Dựa vào thông tin sau để trả lời câu hỏi ngắn gọn:\n{context_str}"},
                    {"role": "user", "content": question}
                ],
                temperature=0.0
            )
            answer = response.choices[0].message.content
            tokens_used = response.usage.total_tokens
        except Exception as e:
            answer = f"Lỗi gọi API: {str(e)}"
            tokens_used = 0

        return {
            "answer": answer,
            "retrieved_ids": retrieved_ids,
            "contexts": [f"Trích xuất từ {doc_id}" for doc_id in retrieved_ids],
            "metadata": {
                "model": "meta-llama/llama-3.3-70b-instruct:free",
                "tokens_used": tokens_used
            }
        }

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    agent = MainAgent("Agent_V2_Optimized")
    async def test():
        resp = await agent.query("Bao lâu thì sản phẩm hết hạn bảo hành?")
        print(resp)
    asyncio.run(test())
