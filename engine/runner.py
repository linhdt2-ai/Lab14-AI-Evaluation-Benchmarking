"""
Benchmark Runner - Chạy toàn bộ pipeline đánh giá bất đồng bộ (Async).

Features:
- Async batch processing với asyncio.gather
- Cost & token tracking cho mỗi test case
- tqdm progress bar
- Error handling: failed cases không làm crash toàn bộ run
"""

import asyncio
import time
from typing import List, Dict, Optional

from tqdm.asyncio import tqdm


class BenchmarkRunner:
    def __init__(self, agent, evaluator, judge):
        """
        agent: MainAgent instance
        evaluator: RAGASEvaluator instance
        judge: LLMJudge instance
        """
        self.agent = agent
        self.evaluator = evaluator
        self.judge = judge

    async def run_single_test(self, test_case: Dict) -> Dict:
        """Chạy đầy đủ pipeline cho 1 test case."""
        start_time = time.perf_counter()

        try:
            # Step 1: Agent RAG
            response = await self.agent.query(test_case["question"])
            agent_latency = time.perf_counter() - start_time

            # Gán retrieved_ids vào test_case để retrieval_eval dùng
            test_case_with_retrieved = {
                **test_case,
                "retrieved_ids": response.get("retrieved_ids", []),
            }

            # Step 2: RAGAS Metrics + Multi-Judge (song song)
            ragas_task = self.evaluator.score(test_case_with_retrieved, response)
            judge_task = self.judge.evaluate_multi_judge(
                test_case["question"],
                response["answer"],
                test_case.get("expected_answer", ""),
            )

            ragas_scores, judge_result = await asyncio.gather(ragas_task, judge_task)

            total_latency = time.perf_counter() - start_time

            # Tổng hợp cost
            agent_cost = response["metadata"].get("cost_usd", 0.0)
            ragas_cost = ragas_scores.get("ragas_cost_usd", 0.0)
            judge_cost = judge_result.get("judge_cost_usd", 0.0)
            total_cost = agent_cost + ragas_cost + judge_cost

            # Tổng hợp tokens
            agent_tokens = response["metadata"].get("tokens_used", 0)
            ragas_tokens = ragas_scores.get("ragas_tokens", 0)
            total_tokens = agent_tokens + ragas_tokens

            return {
                "test_case": test_case["question"],
                "agent_response": response["answer"],
                "retrieved_ids": response.get("retrieved_ids", []),
                "expected_retrieval_ids": test_case.get("expected_retrieval_ids", []),
                "latency_sec": round(total_latency, 3),
                "agent_latency_sec": round(agent_latency, 3),
                "ragas": ragas_scores,
                "judge": judge_result,
                "metadata": {
                    "difficulty": test_case.get("metadata", {}).get("difficulty", "unknown"),
                    "type": test_case.get("metadata", {}).get("type", "unknown"),
                    "agent_model": response["metadata"].get("model"),
                    "agent_version": response["metadata"].get("version"),
                    "total_tokens": total_tokens,
                    "agent_tokens": agent_tokens,
                    "ragas_tokens": ragas_tokens,
                    "total_cost_usd": round(total_cost, 6),
                    "agent_cost_usd": round(agent_cost, 6),
                    "ragas_cost_usd": round(ragas_cost, 6),
                    "judge_cost_usd": round(judge_cost, 6),
                },
                "status": "pass" if judge_result["final_score"] >= float(
                    __import__("os").getenv("PASS_THRESHOLD", "3.0")
                ) else "fail",
                "error": None,
            }

        except Exception as e:
            total_latency = time.perf_counter() - start_time
            return {
                "test_case": test_case.get("question", "N/A"),
                "agent_response": "",
                "retrieved_ids": [],
                "expected_retrieval_ids": test_case.get("expected_retrieval_ids", []),
                "latency_sec": round(total_latency, 3),
                "agent_latency_sec": 0.0,
                "ragas": {},
                "judge": {"final_score": 0, "agreement_rate": 0, "individual_scores": {}},
                "metadata": {"total_cost_usd": 0.0, "total_tokens": 0},
                "status": "error",
                "error": str(e),
            }

    async def run_all(
        self,
        dataset: List[Dict],
        batch_size: int = 5,
        desc: str = "Benchmarking",
    ) -> List[Dict]:
        """
        Chạy toàn bộ dataset theo batches để tránh Rate Limit.
        Hiển thị tiến độ với tqdm.
        """
        results = []
        total_batches = (len(dataset) + batch_size - 1) // batch_size

        print(f"\n⚡ Chạy {len(dataset)} test cases | Batch size: {batch_size} | Batches: {total_batches}")

        with tqdm(total=len(dataset), desc=desc, unit="case") as pbar:
            for i in range(0, len(dataset), batch_size):
                batch = dataset[i: i + batch_size]
                tasks = [self.run_single_test(case) for case in batch]
                batch_results = await asyncio.gather(*tasks)
                results.extend(batch_results)
                pbar.update(len(batch))

                # Tránh rate limit giữa các batch
                if i + batch_size < len(dataset):
                    await asyncio.sleep(0.5)

        # Summary sau khi chạy xong
        passed = sum(1 for r in results if r["status"] == "pass")
        failed = sum(1 for r in results if r["status"] == "fail")
        errors = sum(1 for r in results if r["status"] == "error")
        total_cost = sum(r["metadata"].get("total_cost_usd", 0) for r in results)
        total_tokens = sum(r["metadata"].get("total_tokens", 0) for r in results)
        avg_latency = sum(r["latency_sec"] for r in results) / len(results)

        print(f"\n  ✅ Pass: {passed} | ❌ Fail: {failed} | ⚠️ Error: {errors}")
        print(f"  💰 Total cost: ${total_cost:.4f} | 🔤 Tokens: {total_tokens:,}")
        print(f"  ⏱️  Avg latency: {avg_latency:.2f}s")

        return results
