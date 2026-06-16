"""
main.py — Lab Day 14: AI Evaluation Factory
Orchestrates full benchmark pipeline:
  1. Tải Golden Dataset
  2. Chạy V1 Benchmark (async)
  3. Chạy V2 Benchmark (async)
  4. Regression Analysis + Release Gate
  5. Lưu reports/summary.json và reports/benchmark_results.json
"""
import asyncio
import json
import os
import time
from typing import Dict, List, Optional, Tuple

from engine.runner import BenchmarkRunner
from engine.llm_judge import LLMJudge
from engine.retrieval_eval import RetrievalEvaluator
from agent.main_agent import MainAgent, MainAgentV2
from dotenv import load_dotenv

load_dotenv()

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")

# ─────────────────────────────────────────────────────────────────────────────
# ExpertEvaluator: tích hợp RetrievalEvaluator thực sự
# ─────────────────────────────────────────────────────────────────────────────
class ExpertEvaluator:
    """
    Kết hợp:
    - Retrieval Evaluation (Hit Rate, MRR) — dùng RetrievalEvaluator
    - Answer Quality (Faithfulness, Relevancy) — xấp xỉ bằng overlap scoring
    """
    def __init__(self):
        self.retrieval_eval = RetrievalEvaluator(top_k=3)

    def _token_overlap(self, reference: str, candidate: str) -> float:
        """Xấp xỉ Faithfulness bằng token overlap (F1-style)."""
        ref_tokens = set(reference.lower().split())
        cand_tokens = set(candidate.lower().split())
        if not ref_tokens or not cand_tokens:
            return 0.0
        intersection = ref_tokens & cand_tokens
        precision = len(intersection) / len(cand_tokens)
        recall = len(intersection) / len(ref_tokens)
        if precision + recall == 0:
            return 0.0
        f1 = 2 * precision * recall / (precision + recall)
        return round(min(f1 * 1.5, 1.0), 4)  # scale up vì câu trả lời tự nhiên có nhiều từ ngữ khác

    async def score(self, case: Dict, response: Dict) -> Dict:
        """Tính toán tất cả metrics cho một test case."""
        answer = response.get("answer", "")
        expected = case.get("expected_answer", "")
        context = " ".join(response.get("contexts", []))

        # Faithfulness: câu trả lời có dựa trên context không?
        faithfulness = self._token_overlap(context, answer) if context else 0.5

        # Relevancy: câu trả lời có trả lời đúng câu hỏi không?
        relevancy = self._token_overlap(expected, answer) if expected else 0.5

        # Retrieval metrics
        expected_ids = case.get("expected_retrieval_ids", [])
        retrieved_ids = response.get("retrieved_ids", [])
        hit_rate = self.retrieval_eval.calculate_hit_rate(expected_ids, retrieved_ids)
        mrr = self.retrieval_eval.calculate_mrr(expected_ids, retrieved_ids)

        return {
            "faithfulness": round(faithfulness, 4),
            "relevancy": round(relevancy, 4),
            "retrieval": {
                "hit_rate": hit_rate,
                "mrr": round(mrr, 4),
                "expected_ids": expected_ids,
                "retrieved_ids": retrieved_ids
            }
        }


# ─────────────────────────────────────────────────────────────────────────────
# Release Gate Logic
# ─────────────────────────────────────────────────────────────────────────────
RELEASE_THRESHOLDS = {
    "min_avg_score": 3.5,       # LLM Judge score phải ≥ 3.5/5
    "min_hit_rate": 0.5,        # Hit Rate phải ≥ 50%
    "min_agreement_rate": 0.5,  # Multi-Judge agreement ≥ 50% (thực tế khi 1 judge bị rate limit)
    "min_delta": 0.0,           # V2 phải ≥ V1 (không regression)
}


def release_gate(v1_summary: Dict, v2_summary: Dict) -> Dict:
    """
    Tự động quyết định Release hoặc Rollback dựa trên các ngưỡng chất lượng.
    Returns: {"decision": "APPROVE"|"BLOCK", "reasons": [...], "passed": [...]}
    """
    m2 = v2_summary["metrics"]
    m1 = v1_summary["metrics"]
    delta = m2["avg_score"] - m1["avg_score"]

    checks = {
        "score_threshold": m2["avg_score"] >= RELEASE_THRESHOLDS["min_avg_score"],
        "hit_rate_threshold": m2["hit_rate"] >= RELEASE_THRESHOLDS["min_hit_rate"],
        "agreement_threshold": m2["agreement_rate"] >= RELEASE_THRESHOLDS["min_agreement_rate"],
        "no_regression": delta >= RELEASE_THRESHOLDS["min_delta"],
    }

    passed = [k for k, v in checks.items() if v]
    failed = [k for k, v in checks.items() if not v]
    decision = "APPROVE" if len(failed) == 0 else "BLOCK"

    return {
        "decision": decision,
        "delta": round(delta, 4),
        "v1_score": m1["avg_score"],
        "v2_score": m2["avg_score"],
        "checks": checks,
        "passed_checks": passed,
        "failed_checks": failed,
        "thresholds": RELEASE_THRESHOLDS
    }


# ─────────────────────────────────────────────────────────────────────────────
# Core benchmark function
# ─────────────────────────────────────────────────────────────────────────────
async def run_benchmark(
    agent, version_name: str, dataset: List[Dict]
) -> Tuple[Optional[List[Dict]], Optional[Dict]]:
    """Chạy full benchmark cho một agent version."""
    print(f"\n{'='*60}")
    print(f"🚀 Chạy Benchmark: {version_name}")
    print(f"{'='*60}")

    judge = LLMJudge()
    evaluator = ExpertEvaluator()
    runner = BenchmarkRunner(agent, evaluator, judge)

    t_start = time.perf_counter()
    results = await runner.run_all(dataset, batch_size=5)
    elapsed = time.perf_counter() - t_start

    total = len(results)
    if total == 0:
        return None, None

    # Tổng hợp metrics
    avg_score = sum(r["judge"]["final_score"] for r in results) / total
    avg_hit_rate = sum(r["ragas"]["retrieval"]["hit_rate"] for r in results) / total
    avg_mrr = sum(r["ragas"]["retrieval"]["mrr"] for r in results) / total
    avg_agreement = sum(r["judge"]["agreement_rate"] for r in results) / total
    avg_faithfulness = sum(r["ragas"]["faithfulness"] for r in results) / total
    avg_relevancy = sum(r["ragas"]["relevancy"] for r in results) / total
    pass_count = sum(1 for r in results if r["status"] == "pass")
    fail_count = total - pass_count

    # Conflict stats
    conflict_count = sum(1 for r in results if r["judge"].get("conflict", False))

    cost_report = runner.get_cost_report()

    summary = {
        "metadata": {
            "version": version_name,
            "total": total,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "elapsed_seconds": round(elapsed, 2),
            "agent_model": getattr(agent, 'model', 'unknown')
        },
        "metrics": {
            "avg_score": round(avg_score, 4),
            "hit_rate": round(avg_hit_rate, 4),
            "avg_mrr": round(avg_mrr, 4),
            "agreement_rate": round(avg_agreement, 4),
            "avg_faithfulness": round(avg_faithfulness, 4),
            "avg_relevancy": round(avg_relevancy, 4),
            "pass_count": pass_count,
            "fail_count": fail_count,
            "pass_rate": round(pass_count / total, 4),
            "conflict_count": conflict_count,
            "total_tokens": cost_report["total_tokens"],
            "estimated_cost_usd": cost_report["total_cost_usd"]
        }
    }

    print(f"\n📊 Kết quả {version_name}:")
    print(f"  Avg Score (LLM Judge): {avg_score:.2f}/5.0")
    print(f"  Hit Rate:              {avg_hit_rate*100:.1f}%")
    print(f"  MRR:                   {avg_mrr:.3f}")
    print(f"  Agreement Rate:        {avg_agreement*100:.1f}%")
    print(f"  Pass/Fail:             {pass_count}/{fail_count}")
    print(f"  Conflicts resolved:    {conflict_count}")
    print(f"  Cost:                  ${cost_report['total_cost_usd']:.4f}")
    print(f"  Time:                  {elapsed:.1f}s")

    return results, summary


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────
async def main():
    print("🏭 AI Evaluation Factory — Lab Day 14")
    print("=" * 60)

    # Load dataset
    if not os.path.exists("data/golden_set.jsonl"):
        print("❌ Thiếu data/golden_set.jsonl. Hãy chạy 'python data/synthetic_gen.py' trước.")
        return

    with open("data/golden_set.jsonl", "r", encoding="utf-8") as f:
        dataset = [json.loads(line) for line in f if line.strip()]

    if not dataset:
        print("❌ File data/golden_set.jsonl rỗng.")
        return

    print(f"📂 Tải {len(dataset)} test cases từ golden_set.jsonl")

    # V1 Benchmark
    agent_v1 = MainAgent(version="v1", top_k=3)
    v1_results, v1_summary = await run_benchmark(agent_v1, "Agent_V1_Base", dataset)

    if not v1_summary:
        print("❌ V1 Benchmark thất bại.")
        return

    # V2 Benchmark
    agent_v2 = MainAgentV2()
    v2_results, v2_summary = await run_benchmark(agent_v2, "Agent_V2_Optimized", dataset)

    if not v2_summary:
        print("❌ V2 Benchmark thất bại.")
        return

    # Regression & Release Gate
    gate = release_gate(v1_summary, v2_summary)
    v2_summary["regression"] = gate

    print("\n" + "=" * 60)
    print("📊 REGRESSION ANALYSIS")
    print("=" * 60)
    print(f"  V1 Avg Score: {gate['v1_score']:.4f}")
    print(f"  V2 Avg Score: {gate['v2_score']:.4f}")
    print(f"  Delta:        {'+' if gate['delta'] >= 0 else ''}{gate['delta']:.4f}")
    print(f"  Checks passed: {gate['passed_checks']}")
    print(f"  Checks failed: {gate['failed_checks']}")

    if gate["decision"] == "APPROVE":
        print("\n  ✅ QUYẾT ĐỊNH: CHẤP NHẬN BẢN CẬP NHẬT (APPROVE RELEASE)")
    else:
        print("\n  ❌ QUYẾT ĐỊNH: TỪ CHỐI PHÁT HÀNH (BLOCK RELEASE)")
        print(f"     Lý do: {', '.join(gate['failed_checks'])}")

    # Lưu reports
    os.makedirs("reports", exist_ok=True)

    with open("reports/summary.json", "w", encoding="utf-8") as f:
        json.dump(v2_summary, f, ensure_ascii=False, indent=2)

    with open("reports/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(v2_results, f, ensure_ascii=False, indent=2)

    with open("reports/v1_summary.json", "w", encoding="utf-8") as f:
        json.dump(v1_summary, f, ensure_ascii=False, indent=2)

    print("\n💾 Đã lưu:")
    print("  reports/summary.json")
    print("  reports/benchmark_results.json")
    print("  reports/v1_summary.json")
    print("\n🎯 Chạy 'python check_lab.py' để kiểm tra trước khi nộp bài.")


if __name__ == "__main__":
    asyncio.run(main())
