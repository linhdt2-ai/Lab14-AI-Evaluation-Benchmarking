import asyncio
import time
from typing import List, Dict

class BenchmarkRunner:
    def __init__(self, agent, evaluator, judge):
        self.agent = agent
        self.evaluator = evaluator
        self.judge = judge

    async def run_single_test(self, test_case: Dict, semaphore: asyncio.Semaphore) -> Dict:
        async with semaphore:
            start_time = time.perf_counter()
            
            # 1. Gọi Agent
            response = await self.agent.query(test_case["question"])
            latency = time.perf_counter() - start_time
            
            # 2. Chạy RAGAS/Retrieval metrics
            ragas_scores = await self.evaluator.score(test_case, response)
            
            # 3. Chạy Multi-Judge
            judge_result = await self.judge.evaluate_multi_judge(
                test_case["question"], 
                response["answer"], 
                test_case["expected_answer"]
            )
            
            # Tính toán lượng token và chi phí ước tính
            # Token từ Agent
            agent_tokens = response.get("metadata", {}).get("tokens_used", 150)
            # Token ước tính cho Judges (mỗi Judge gọi prompt dài khoảng 800-1000 tokens)
            judge_tokens = 2000  # Ước lượng tổng input+output cho các Judge gọi API
            
            total_tokens = agent_tokens + judge_tokens
            
            # Giá tiền ước tính (gpt-4o-mini trung bình $0.15/1M input, $0.60/1M output)
            # Tính trung bình $0.30/1M tokens cho hỗn hợp
            estimated_cost = (total_tokens / 1_000_000) * 0.30

            return {
                "test_case": test_case["question"],
                "agent_response": response["answer"],
                "latency": latency,
                "ragas": ragas_scores,
                "judge": judge_result,
                "tokens_used": total_tokens,
                "cost": estimated_cost,
                "status": "fail" if judge_result["final_score"] < 3 else "pass"
            }

    async def run_all(self, dataset: List[Dict], batch_size: int = 5) -> List[Dict]:
        """
        Chạy song song sử dụng Semaphore để giới hạn luồng đồng thời, 
        tránh bị khóa API Rate Limit khi gọi OpenAI.
        """
        semaphore = asyncio.Semaphore(batch_size)
        tasks = [self.run_single_test(case, semaphore) for case in dataset]
        results = await asyncio.gather(*tasks)
        return results
