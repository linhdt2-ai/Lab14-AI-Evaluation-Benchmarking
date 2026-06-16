import asyncio
from typing import Dict, Any
from openai import AsyncOpenAI
import re
import os

class MultiModelJudge:
    def __init__(self):
        # 2 mô hình khác nhau miễn phí của OpenRouter
        self.models = ["meta-llama/llama-3.3-70b-instruct:free", "meta-llama/llama-3.2-3b-instruct:free"]
        self.client = AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv("OPENROUTER_API_KEY")
        )
        
    async def call_model(self, model_name: str, question: str, answer: str, ground_truth: str) -> int:
        """
        Gọi LLM API thực tế để chấm điểm từ 1-5.
        """
        prompt = f"""Đánh giá câu trả lời sau đây dựa trên Đáp án chuẩn (Ground truth).
Câu hỏi: {question}
Đáp án chuẩn: {ground_truth}
Câu trả lời của AI: {answer}

Bạn hãy chấm điểm từ 1 đến 5 để đánh giá mức độ chính xác của 'Câu trả lời của AI' so với 'Đáp án chuẩn' (1 = Sai hoàn toàn, 5 = Đúng hoàn toàn).
Chỉ trả lời bằng duy nhất MỘT CON SỐ nguyên từ 1 đến 5, không thêm bất kỳ văn bản nào khác.
"""
        try:
            response = await self.client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_tokens=10
            )
            content = response.choices[0].message.content.strip()
            
            # Trích xuất số nguyên từ phản hồi
            numbers = re.findall(r'[1-5]', content)
            if numbers:
                return int(numbers[0])
            return 3 # Điểm mặc định nếu AI không trả về số rõ ràng
        except Exception as e:
            print(f"Judge Error ({model_name}): {e}")
            return 3 # Mặc định nếu gặp lỗi (VD: Rate limit)

    async def evaluate_multi_judge(self, question: str, answer: str, ground_truth: str) -> Dict[str, Any]:
        """
        Gọi 2 model đồng thời qua asyncio.gather.
        """
        tasks = [self.call_model(model, question, answer, ground_truth) for model in self.models]
        scores = await asyncio.gather(*tasks)
        
        score_a, score_b = scores
        avg_score = (score_a + score_b) / 2.0
        
        # Tính agreement rate
        diff = abs(score_a - score_b)
        if diff == 0:
            agreement = 1.0
        elif diff == 1:
            agreement = 0.8
        elif diff == 2:
            agreement = 0.5
        else:
            agreement = 0.2
            
        return {
            "final_score": avg_score,
            "agreement_rate": agreement,
            "individual_scores": {
                self.models[0]: score_a,
                self.models[1]: score_b
            },
            "reasoning": f"Độ lệch điểm: {diff}. Thống nhất chấm {avg_score} điểm."
        }
