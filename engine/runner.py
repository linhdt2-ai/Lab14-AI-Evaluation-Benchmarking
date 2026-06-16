"""
BenchmarkRunner — Lab Day 14
Async runner với batch processing, cost tracking, và progress reporting.
"""
import asyncio
import time
from typing import List, Dict, Any


class BenchmarkRunner:
    def __init__(self, agent, evaluator, judge):
        self.agent = agent
        self.evaluator = evaluator
        self.judge = judge
        self.total_tokens = 0
        self.total_cost_usd = 0.0

    def _estimate_cost(self, tokens: int, model: str = "gpt-4o-mini") -> float:
        """Ước tính chi phí dựa trên số token và model."""
        # Giá theo OpenAI pricing (USD per 1M tokens, input+output avg)
        pricing = {
            "gpt-4o-mini": 0.30,     # $0.15 input + $0.60 output → avg ~$0.30/1M
            "gpt-4o": 5.00,           # $2.50 input + $10.00 output → avg ~$5.00/1M
            "gemini-1.5-flash": 0.075 # Free tier / $0.075/1M tokens
        }
        rate = pricing.get(model, 0.30)
        return (tokens / 1_000_000) * rate

    async def run_single_test(self, test_case: Dict) -> Dict:
        """Chạy một test case qua đầy đủ pipeline: Agent → RAGAS → Multi-Judge."""
        start_time = time.perf_counter()

        # 1. Gọi Agent
        try:
            response = await self.agent.query(test_case["question"])
        except Exception as e:
            response = {
                "answer": f"[ERROR] Agent failed: {e}",
                "contexts": [],
                "retrieved_ids": [],
                "metadata": {"tokens_used": 0, "model": "error"}
            }
        latency = time.perf_counter() - start_time

        # 2. Chạy RAGAS metrics (với retrieval)
        try:
            ragas_scores = await self.evaluator.score(test_case, response)
        except Exception as e:
            ragas_scores = {
                "faithfulness": 0.0,
                "relevancy": 0.0,
                "retrieval": {"hit_rate": 0.0, "mrr": 0.0}
            }

        # 3. Chạy Multi-Judge
        try:
            judge_result = await self.judge.evaluate_multi_judge(
                test_case["question"],
                response["answer"],
                test_case.get("expected_answer", "")
            )
        except Exception as e:
            judge_result = {
                "final_score": 2.5,
                "agreement_rate": 0.0,
                "individual_scores": {},
                "reasoning": f"Judge error: {e}"
            }

        # Tracking cost
        tokens = response["metadata"].get("tokens_used", 0)
        judge_tokens = judge_result.get("tokens_used", 0)
        total_tokens = tokens + judge_tokens
        self.total_tokens += total_tokens
        self.total_cost_usd += self._estimate_cost(total_tokens)

        status = "pass" if judge_result["final_score"] >= 3.5 else "fail"

        return {
            "id": test_case.get("id", "unknown"),
            "test_case": test_case["question"],
            "agent_response": response["answer"],
            "retrieved_ids": response.get("retrieved_ids", []),
            "expected_retrieval_ids": test_case.get("expected_retrieval_ids", []),
            "latency": round(latency, 3),
            "tokens_used": total_tokens,
            "cost_usd": round(self._estimate_cost(total_tokens), 6),
            "ragas": ragas_scores,
            "judge": judge_result,
            "status": status,
            "metadata": test_case.get("metadata", {})
        }

    async def run_all(self, dataset: List[Dict], batch_size: int = 5) -> List[Dict]:
        """
        Chạy song song với asyncio.gather, batch_size để tránh rate limit.
        In progress report sau mỗi batch.
        """
        results = []
        total = len(dataset)
        start = time.perf_counter()

        for i in range(0, total, batch_size):
            batch = dataset[i:i + batch_size]
            tasks = [self.run_single_test(case) for case in batch]
            batch_results = await asyncio.gather(*tasks)
            results.extend(batch_results)

            done = min(i + batch_size, total)
            elapsed = time.perf_counter() - start
            rate = done / elapsed if elapsed > 0 else 0
            print(f"  ⏳ [{done}/{total}] — {elapsed:.1f}s — {rate:.1f} cases/s "
                  f"— Cost so far: ${self.total_cost_usd:.4f}")

        total_elapsed = time.perf_counter() - start
        print(f"\n  ✅ Hoàn thành {total} cases trong {total_elapsed:.1f}s")
        print(f"  💰 Tổng tokens: {self.total_tokens:,} | Tổng chi phí: ${self.total_cost_usd:.4f}")
        return results

    def get_cost_report(self) -> Dict[str, Any]:
        return {
            "total_tokens": self.total_tokens,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "cost_per_case": round(self.total_cost_usd / max(1, 1), 6)
        }
