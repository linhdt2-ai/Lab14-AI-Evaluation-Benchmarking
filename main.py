import asyncio
import sys

# Force utf-8 encoding for standard output to avoid UnicodeEncodeError on Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')
import json
import os
from dotenv import load_dotenv
load_dotenv()
import time
from engine.runner import BenchmarkRunner
from agent.main_agent import MainAgent
from engine.retrieval_eval import Evaluator
from engine.llm_judge import MultiModelJudge

async def run_benchmark_with_results(agent_version: str):
    print(f"🚀 Khởi động Benchmark cho {agent_version}...")

    if not os.path.exists("data/golden_set.jsonl"):
        print("❌ Thiếu data/golden_set.jsonl. Hãy chạy 'python data/synthetic_gen.py' trước.")
        return None, None

    with open("data/golden_set.jsonl", "r", encoding="utf-8") as f:
        dataset = [json.loads(line) for line in f if line.strip()][:2] # Chỉ dùng 2 câu để test nhanh API Free

    if not dataset:
        print("❌ File data/golden_set.jsonl rỗng. Hãy tạo ít nhất 1 test case.")
        return None, None

    agent = MainAgent(agent_version)
    evaluator = Evaluator()
    judge = MultiModelJudge()

    runner = BenchmarkRunner(agent, evaluator, judge)
    start_time = time.perf_counter()
    results = await runner.run_all(dataset, batch_size=1)
    total_time = time.perf_counter() - start_time

    total = len(results)
    avg_score = sum(r["judge"]["final_score"] for r in results) / total
    hit_rate = sum(r["ragas"]["retrieval"]["hit_rate"] for r in results) / total
    agreement_rate = sum(r["judge"]["agreement_rate"] for r in results) / total
    total_cost = sum(r.get("cost_estimate", 0) for r in results)
    
    summary = {
        "metadata": {
            "version": agent_version, 
            "total": total, 
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_time_seconds": round(total_time, 2)
        },
        "metrics": {
            "avg_score": round(avg_score, 2),
            "hit_rate": round(hit_rate, 2),
            "agreement_rate": round(agreement_rate, 2),
            "total_cost_usd": round(total_cost, 4)
        }
    }
    return results, summary

async def run_benchmark(version):
    _, summary = await run_benchmark_with_results(version)
    return summary

async def main():
    print("=== CHẠY REGRESSION TESTING ===")
    v1_summary = await run_benchmark("Agent_V1_Base")
    
    print("\n--- CHUYỂN SANG PHIÊN BẢN V2 ---")
    v2_results, v2_summary = await run_benchmark_with_results("Agent_V2_Optimized")
    
    if not v1_summary or not v2_summary:
        print("❌ Lỗi trong quá trình chạy.")
        return

    print("\n📊 --- KẾT QUẢ SO SÁNH (REGRESSION) ---")
    delta_score = v2_summary["metrics"]["avg_score"] - v1_summary["metrics"]["avg_score"]
    delta_hit = v2_summary["metrics"]["hit_rate"] - v1_summary["metrics"]["hit_rate"]
    
    print(f"V1 Score: {v1_summary['metrics']['avg_score']:.2f} | Hit Rate: {v1_summary['metrics']['hit_rate']:.2f}")
    print(f"V2 Score: {v2_summary['metrics']['avg_score']:.2f} | Hit Rate: {v2_summary['metrics']['hit_rate']:.2f}")
    print(f"Delta Score: {'+' if delta_score >= 0 else ''}{delta_score:.2f}")
    print(f"Delta Hit Rate: {'+' if delta_hit >= 0 else ''}{delta_hit:.2f}")
    
    # Xuất báo cáo
    os.makedirs("reports", exist_ok=True)
    with open("reports/summary.json", "w", encoding="utf-8") as f:
        json.dump(v2_summary, f, ensure_ascii=False, indent=2)
    with open("reports/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(v2_results, f, ensure_ascii=False, indent=2)
    print(f"\n✅ Đã lưu kết quả vào thư mục reports/")

    # Logic Release Gate
    print("\n🚪 --- RELEASE GATE ---")
    if delta_score > 0 and v2_summary["metrics"]["hit_rate"] > 0.8:
        print("✅ QUYẾT ĐỊNH: CHẤP NHẬN BẢN CẬP NHẬT (APPROVE). V2 thể hiện tốt hơn.")
    else:
        print("❌ QUYẾT ĐỊNH: TỪ CHỐI (BLOCK RELEASE). V2 không đạt tiêu chuẩn nâng cấp.")

if __name__ == "__main__":
    asyncio.run(main())
