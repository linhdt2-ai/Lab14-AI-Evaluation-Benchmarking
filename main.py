"""
Main Entry Point - AI Evaluation Factory

Pipeline:
1. Tải Golden Dataset
2. Chạy Benchmark V1 (baseline agent)
3. Chạy Benchmark V2 (optimized agent)
4. Regression Gate: So sánh V1 vs V2
5. Lưu reports/summary.json và reports/benchmark_results.json

Chạy: python main.py
"""

import asyncio
import json
import os
import sys
import time
from typing import Optional, Tuple, List, Dict

from dotenv import load_dotenv

from engine.runner import BenchmarkRunner
from engine.ragas_eval import RAGASEvaluator
from engine.llm_judge import LLMJudge
from engine.retrieval_eval import RetrievalEvaluator
from agent.main_agent import MainAgent

# Fix encoding cho Windows console (tránh lỗi với emoji và tiếng Việt)
if sys.platform.startswith("win"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

load_dotenv()

# ──────────────────────────────────────────────
# Config
# ──────────────────────────────────────────────
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "5"))
PASS_THRESHOLD = float(os.getenv("PASS_THRESHOLD", "3.0"))
REGRESSION_MIN_SCORE_DELTA = float(os.getenv("REGRESSION_MIN_SCORE_DELTA", "0.05"))
REGRESSION_MAX_LATENCY_SEC = float(os.getenv("REGRESSION_MAX_LATENCY_SEC", "5.0"))
REGRESSION_MAX_TOKENS_PER_CASE = int(os.getenv("REGRESSION_MAX_TOKENS_PER_CASE", "2000"))
REPORTS_DIR = os.getenv("REPORTS_DIR", "reports")


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────
def load_dataset() -> Optional[List[Dict]]:
    path = "data/golden_set.jsonl"
    if not os.path.exists(path):
        print("❌ Thiếu data/golden_set.jsonl. Hãy chạy 'python data/synthetic_gen.py' trước.")
        return None
    with open(path, "r", encoding="utf-8") as f:
        dataset = [json.loads(line) for line in f if line.strip()]
    if not dataset:
        print("❌ File data/golden_set.jsonl rỗng.")
        return None
    print(f"✅ Đã tải {len(dataset)} test cases từ golden dataset.")
    return dataset


def safe_float(val, default=0.0) -> float:
    if val is None:
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def compute_summary(results: List[Dict], version: str, elapsed: float) -> Dict:
    """Tổng hợp metrics từ danh sách kết quả."""
    valid = [r for r in results if r["status"] != "error"]
    if not valid:
        return {}

    total = len(results)
    passed = sum(1 for r in results if r["status"] == "pass")

    # Scores
    avg_score = sum(safe_float(r["judge"].get("final_score"), 0.0) for r in valid) / len(valid)
    avg_faithfulness = sum(safe_float(r["ragas"].get("faithfulness"), 0.0) for r in valid) / len(valid)
    avg_relevancy = sum(safe_float(r["ragas"].get("answer_relevancy"), 0.0) for r in valid) / len(valid)
    avg_agreement = sum(safe_float(r["judge"].get("agreement_rate"), 0.0) for r in valid) / len(valid)
    avg_kappa = sum(safe_float(r["judge"].get("cohens_kappa"), 0.0) for r in valid) / len(valid)

    # Retrieval (bỏ qua adversarial cases với expected_ids rỗng)
    retrieval_cases = [r for r in valid if r.get("expected_retrieval_ids")]
    hit_rates = [safe_float(r["ragas"]["retrieval"]["hit_rate"], 0.0) for r in retrieval_cases if "retrieval" in r["ragas"]]
    mrr_scores = [safe_float(r["ragas"]["retrieval"]["mrr"], 0.0) for r in retrieval_cases if "retrieval" in r["ragas"]]
    avg_hit_rate = sum(hit_rates) / len(hit_rates) if hit_rates else 0.0
    avg_mrr = sum(mrr_scores) / len(mrr_scores) if mrr_scores else 0.0

    # Performance
    avg_latency = sum(r["latency_sec"] for r in results) / len(results)
    total_cost = sum(r["metadata"].get("total_cost_usd", 0) for r in results)
    total_tokens = sum(r["metadata"].get("total_tokens", 0) for r in results)
    avg_tokens = total_tokens / len(results)
    cost_per_case = total_cost / len(results)

    # Conflicts
    conflict_cases = sum(1 for r in valid if r["judge"].get("is_conflict", False))

    return {
        "metadata": {
            "version": version,
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(passed / total, 4),
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "elapsed_seconds": round(elapsed, 1),
        },
        "metrics": {
            # LLM Judge
            "avg_score": round(avg_score, 3),
            "agreement_rate": round(avg_agreement, 3),
            "cohens_kappa": round(avg_kappa, 3),
            "conflict_cases": conflict_cases,
            # RAGAS
            "faithfulness": round(avg_faithfulness, 3),
            "answer_relevancy": round(avg_relevancy, 3),
            # Retrieval
            "hit_rate": round(avg_hit_rate, 4),
            "mrr": round(avg_mrr, 4),
            "retrieval_cases_evaluated": len(hit_rates),
            # Performance & Cost
            "avg_latency_sec": round(avg_latency, 3),
            "total_cost_usd": round(total_cost, 4),
            "cost_per_case_usd": round(cost_per_case, 6),
            "total_tokens": total_tokens,
            "avg_tokens_per_case": round(avg_tokens, 1),
        },
    }


def regression_gate(v1_summary: Dict, v2_summary: Dict) -> Dict:
    """
    Multi-threshold Regression Gate.
    APPROVE nếu V2 vượt qua TẤT CẢ 3 điều kiện:
    1. Score cải thiện >= REGRESSION_MIN_SCORE_DELTA
    2. Latency không tệ hơn ngưỡng tối đa
    3. Token/case không vượt ngưỡng cost
    """
    v1 = v1_summary["metrics"]
    v2 = v2_summary["metrics"]

    score_delta = v2["avg_score"] - v1["avg_score"]
    hit_rate_delta = v2["hit_rate"] - v1["hit_rate"]
    latency_ok = v2["avg_latency_sec"] <= REGRESSION_MAX_LATENCY_SEC
    cost_ok = v2["avg_tokens_per_case"] <= REGRESSION_MAX_TOKENS_PER_CASE

    conditions = {
        "score_improved": score_delta >= REGRESSION_MIN_SCORE_DELTA,
        "latency_acceptable": latency_ok,
        "cost_acceptable": cost_ok,
    }
    decision = "APPROVE" if all(conditions.values()) else "BLOCK"

    return {
        "decision": decision,
        "score_delta": round(score_delta, 3),
        "hit_rate_delta": round(hit_rate_delta, 4),
        "latency_v1": v1["avg_latency_sec"],
        "latency_v2": v2["avg_latency_sec"],
        "cost_per_case_v1_usd": v1["cost_per_case_usd"],
        "cost_per_case_v2_usd": v2["cost_per_case_usd"],
        "conditions": conditions,
        "thresholds": {
            "min_score_delta": REGRESSION_MIN_SCORE_DELTA,
            "max_latency_sec": REGRESSION_MAX_LATENCY_SEC,
            "max_tokens_per_case": REGRESSION_MAX_TOKENS_PER_CASE,
        },
    }


# ──────────────────────────────────────────────
# Run one benchmark version
# ──────────────────────────────────────────────
async def run_benchmark(
    dataset: List[Dict], version: str
) -> Tuple[List[Dict], Dict]:
    print(f"\n{'='*55}")
    print(f"🚀 Chạy Benchmark: {version}")
    print(f"{'='*55}")

    agent = MainAgent(version=version)
    evaluator = RAGASEvaluator()
    judge = LLMJudge()
    runner = BenchmarkRunner(agent, evaluator, judge)

    start = time.perf_counter()
    results = await runner.run_all(dataset, batch_size=BATCH_SIZE, desc=version)
    elapsed = time.perf_counter() - start

    summary = compute_summary(results, version, elapsed)
    return results, summary


# ──────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────
async def main():
    print("🏭 AI Evaluation Factory - Lab Day 14")
    print("=" * 55)

    dataset = load_dataset()
    if not dataset:
        return

    # Run V1 (baseline)
    v1_results, v1_summary = await run_benchmark(dataset, version="v1")
    if not v1_summary:
        print("❌ V1 benchmark thất bại.")
        return

    # Run V2 (optimized)
    v2_results, v2_summary = await run_benchmark(dataset, version="v2")
    if not v2_summary:
        print("❌ V2 benchmark thất bại.")
        return

    # Regression Gate
    gate = regression_gate(v1_summary, v2_summary)

    # ── In kết quả so sánh ──
    print(f"\n{'='*55}")
    print("📊 REGRESSION COMPARISON REPORT")
    print(f"{'='*55}")
    print(f"{'Metric':<25} {'V1 (Baseline)':>15} {'V2 (Optimized)':>15} {'Delta':>10}")
    print(f"{'-'*65}")

    m1 = v1_summary["metrics"]
    m2 = v2_summary["metrics"]

    metrics_to_show = [
        ("Avg Score (1-5)",    "avg_score",        "{:.3f}"),
        ("Faithfulness",       "faithfulness",     "{:.3f}"),
        ("Answer Relevancy",   "answer_relevancy", "{:.3f}"),
        ("Hit Rate",           "hit_rate",         "{:.3f}"),
        ("MRR",                "mrr",              "{:.3f}"),
        ("Agreement Rate",     "agreement_rate",   "{:.3f}"),
        ("Cohen's Kappa",      "cohens_kappa",     "{:.3f}"),
        ("Avg Latency (s)",    "avg_latency_sec",  "{:.2f}"),
        ("Cost/case (USD)",    "cost_per_case_usd","{:.5f}"),
        ("Avg Tokens/case",    "avg_tokens_per_case","{:.0f}"),
    ]

    for label, key, fmt in metrics_to_show:
        v1_val = m1.get(key, 0)
        v2_val = m2.get(key, 0)
        delta = v2_val - v1_val
        delta_str = f"+{delta:{fmt.strip('{}').lstrip(':')}}" if delta >= 0 else fmt.format(delta)
        print(f"  {label:<23} {fmt.format(v1_val):>15} {fmt.format(v2_val):>15} {delta_str:>10}")

    print(f"\n{'='*55}")
    print("🚦 REGRESSION GATE DECISION")
    print(f"{'='*55}")
    for cond, passed in gate["conditions"].items():
        icon = "✅" if passed else "❌"
        print(f"  {icon} {cond.replace('_', ' ').title()}")

    decision_icon = "✅" if gate["decision"] == "APPROVE" else "❌"
    print(f"\n  {decision_icon} QUYẾT ĐỊNH: {gate['decision']} {'BẢN CẬP NHẬT' if gate['decision'] == 'APPROVE' else '(ROLLBACK)'}")

    # ── Lưu reports ──
    os.makedirs(REPORTS_DIR, exist_ok=True)

    # summary.json: V2 summary + regression gate
    final_summary = {
        **v2_summary,
        "regression": {
            "v1_metrics": v1_summary["metrics"],
            "v2_metrics": v2_summary["metrics"],
            "gate": gate,
        },
    }
    with open(f"{REPORTS_DIR}/summary.json", "w", encoding="utf-8") as f:
        json.dump(final_summary, f, ensure_ascii=False, indent=2)

    # benchmark_results.json: V2 detailed results
    with open(f"{REPORTS_DIR}/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(v2_results, f, ensure_ascii=False, indent=2)

    # v1_results.json: V1 for comparison
    with open(f"{REPORTS_DIR}/v1_results.json", "w", encoding="utf-8") as f:
        json.dump(v1_results, f, ensure_ascii=False, indent=2)

    print(f"\n💾 Reports đã lưu:")
    print(f"  📄 {REPORTS_DIR}/summary.json")
    print(f"  📄 {REPORTS_DIR}/benchmark_results.json")
    print(f"  📄 {REPORTS_DIR}/v1_results.json")
    print(f"\n🎉 Hoàn thành! Chạy 'python check_lab.py' để kiểm tra trước khi nộp bài.")


if __name__ == "__main__":
    asyncio.run(main())
