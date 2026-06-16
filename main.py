import asyncio
import json
import os
import time
import sys
from dotenv import load_dotenv
from engine.runner import BenchmarkRunner
from agent.main_agent import MainAgent
from engine.retrieval_eval import RetrievalEvaluator
from engine.llm_judge import LLMJudge

# Nạp các biến môi trường từ file .env
load_dotenv()

# Đảm bảo mã hóa UTF-8 cho console
try:
    sys.stdout.reconfigure(encoding='utf-8')
except AttributeError:
    pass

async def run_benchmark_with_results(agent_version: str):
    print(f"\n[INFO] Khoi dong Benchmark cho {agent_version}...")

    if not os.path.exists("data/golden_set.jsonl"):
        print("[ERROR] Thieu data/golden_set.jsonl. Hay chay 'python data/synthetic_gen.py' truoc.")
        return None, None

    with open("data/golden_set.jsonl", "r", encoding="utf-8") as f:
        dataset = [json.loads(line) for line in f if line.strip()]

    if not dataset:
        print("[ERROR] File data/golden_set.jsonl rong. Hay tao it nhat 1 test case.")
        return None, None

    # Su dung cac module danh gia thuc te thay vi gia lap
    agent = MainAgent(version=agent_version)
    evaluator = RetrievalEvaluator()
    judge = LLMJudge()

    runner = BenchmarkRunner(agent, evaluator, judge)
    results = await runner.run_all(dataset, batch_size=5)

    total = len(results)
    summary = {
        "metadata": {
            "version": agent_version, 
            "total": total, 
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        },
        "metrics": {
            "avg_score": sum(r["judge"]["final_score"] for r in results) / total,
            "hit_rate": sum(r["ragas"]["retrieval"]["hit_rate"] for r in results) / total,
            "mrr": sum(r["ragas"]["retrieval"]["mrr"] for r in results) / total,
            "agreement_rate": sum(r["judge"]["agreement_rate"] for r in results) / total,
            "faithfulness": sum(r["ragas"]["faithfulness"] for r in results) / total,
            "relevancy": sum(r["ragas"]["relevancy"] for r in results) / total,
            "avg_latency": sum(r["latency"] for r in results) / total,
            "total_tokens": sum(r["tokens_used"] for r in results),
            "total_cost": sum(r["cost"] for r in results)
        }
    }
    return results, summary

async def run_benchmark(version):
    _, summary = await run_benchmark_with_results(version)
    return summary

async def main():
    # 1. Chay benchmark phien ban V1 Base
    v1_summary = await run_benchmark("Agent_V1_Base")
    
    # 2. Chay benchmark phien ban V2 Optimized
    v2_results, v2_summary = await run_benchmark_with_results("Agent_V2_Optimized")
    
    if not v1_summary or not v2_summary:
        print("[ERROR] Khong the chay Benchmark. Kiem tra lai data/golden_set.jsonl.")
        return

    # 3. So sanh hồi quy (Regression Testing)
    print("\n=============================================")
    print("📊 --- KẾT QUẢ SO SÁNH HỒI QUY (REGRESSION) ---")
    print("=============================================")
    
    score_v1 = v1_summary["metrics"]["avg_score"]
    score_v2 = v2_summary["metrics"]["avg_score"]
    delta = score_v2 - score_v1
    
    print(f"Phiên bản V1 (Base):")
    print(f"  - Điểm Judge trung bình: {score_v1:.2f} / 5.0")
    print(f"  - Hit Rate trung bình:   {v1_summary['metrics']['hit_rate']*100:.1f}%")
    print(f"  - MRR trung bình:        {v1_summary['metrics']['mrr']*100:.1f}%")
    print(f"  - Độ đồng thuận:         {v1_summary['metrics']['agreement_rate']*100:.1f}%")
    print(f"  - Thời gian phản hồi:    {v1_summary['metrics']['avg_latency']:.2f}s")
    
    print(f"\nPhiên bản V2 (Optimized):")
    print(f"  - Điểm Judge trung bình: {score_v2:.2f} / 5.0")
    print(f"  - Hit Rate trung bình:   {v2_summary['metrics']['hit_rate']*100:.1f}%")
    print(f"  - MRR trung bình:        {v2_summary['metrics']['mrr']*100:.1f}%")
    print(f"  - Độ đồng thuận:         {v2_summary['metrics']['agreement_rate']*100:.1f}%")
    print(f"  - Độ trung thực (Faith):  {v2_summary['metrics']['faithfulness']*100:.1f}%")
    print(f"  - Độ liên quan (Relev):  {v2_summary['metrics']['relevancy']*100:.1f}%")
    print(f"  - Thời gian phản hồi:    {v2_summary['metrics']['avg_latency']:.2f}s")
    print(f"  - Tổng token tiêu thụ:   {v2_summary['metrics']['total_tokens']} tokens")
    print(f"  - Tổng chi phí ước tính: ${v2_summary['metrics']['total_cost']:.6f}")
    
    print("\n---------------------------------------------")
    print(f"Chênh lệch điểm số (Delta): {'+' if delta >= 0 else ''}{delta:.2f}")
    print("---------------------------------------------")

    os.makedirs("reports", exist_ok=True)
    with open("reports/summary.json", "w", encoding="utf-8") as f:
        json.dump(v2_summary, f, ensure_ascii=False, indent=2)
    with open("reports/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(v2_results, f, ensure_ascii=False, indent=2)

    # Đưa ra quyết định phát hành dựa trên chất lượng
    # Đạt điều kiện release nếu điểm V2 lớn hơn hoặc bằng V1 và có điểm trung bình >= 3.0
    if delta >= 0 and score_v2 >= 3.0:
        print("✅ QUYẾT ĐỊNH RELEASE: CHẤP NHẬN BẢN CẬP NHẬT (APPROVE)")
    else:
        print("❌ QUYẾT ĐỊNH RELEASE: TỪ CHỐI BẢN CẬP NHẬT (BLOCK RELEASE)")
    print("=============================================\n")

if __name__ == "__main__":
    asyncio.run(main())
