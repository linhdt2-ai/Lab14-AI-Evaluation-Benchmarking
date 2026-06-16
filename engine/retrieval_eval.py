"""
Retrieval Evaluator — Lab Day 14
Tính Hit Rate và MRR để đánh giá chất lượng của Retrieval Stage.
"""
from typing import List, Dict, Any


class RetrievalEvaluator:
    def __init__(self, top_k: int = 3):
        self.top_k = top_k

    def calculate_hit_rate(
        self, expected_ids: List[str], retrieved_ids: List[str], top_k: int = None
    ) -> float:
        """
        Hit Rate@K: = 1.0 nếu ít nhất 1 expected_id nằm trong top-K retrieved_ids.
        Công thức: HR = 1 nếu ∃ id ∈ expected_ids : id ∈ retrieved_ids[:K]
        """
        k = top_k or self.top_k
        if not expected_ids or not retrieved_ids:
            return 0.0
        top_retrieved = retrieved_ids[:k]
        hit = any(doc_id in top_retrieved for doc_id in expected_ids)
        return 1.0 if hit else 0.0

    def calculate_mrr(
        self, expected_ids: List[str], retrieved_ids: List[str]
    ) -> float:
        """
        Mean Reciprocal Rank (MRR):
        MRR = 1 / rank_của_kết_quả_đúng_đầu_tiên.
        Nếu không tìm thấy → MRR = 0.
        Ví dụ: kết quả đúng ở vị trí 2 → MRR = 0.5
        """
        if not expected_ids or not retrieved_ids:
            return 0.0
        for i, doc_id in enumerate(retrieved_ids):
            if doc_id in expected_ids:
                return 1.0 / (i + 1)
        return 0.0

    def calculate_precision_at_k(
        self, expected_ids: List[str], retrieved_ids: List[str], top_k: int = None
    ) -> float:
        """
        Precision@K: tỉ lệ kết quả đúng trong top-K.
        P@K = |relevant ∩ retrieved[:K]| / K
        """
        k = top_k or self.top_k
        if not expected_ids or not retrieved_ids:
            return 0.0
        top_retrieved = retrieved_ids[:k]
        hits = sum(1 for doc_id in top_retrieved if doc_id in expected_ids)
        return hits / k

    async def evaluate_batch(self, dataset: List[Dict]) -> Dict[str, Any]:
        """
        Chạy evaluation cho toàn bộ dataset.
        Mỗi case cần có: 'expected_retrieval_ids' và 'retrieved_ids'.
        """
        if not dataset:
            return {"avg_hit_rate": 0.0, "avg_mrr": 0.0, "avg_precision": 0.0, "per_case": []}

        per_case = []
        total_hit_rate = 0.0
        total_mrr = 0.0
        total_precision = 0.0
        evaluated = 0

        for case in dataset:
            expected = case.get("expected_retrieval_ids", [])
            retrieved = case.get("retrieved_ids", [])

            # Nếu không có ground truth IDs, bỏ qua case này
            if not expected:
                continue

            hit_rate = self.calculate_hit_rate(expected, retrieved)
            mrr = self.calculate_mrr(expected, retrieved)
            precision = self.calculate_precision_at_k(expected, retrieved)

            total_hit_rate += hit_rate
            total_mrr += mrr
            total_precision += precision
            evaluated += 1

            per_case.append({
                "case_id": case.get("id", f"case_{evaluated}"),
                "question": case.get("question", "")[:80],
                "expected_ids": expected,
                "retrieved_ids": retrieved,
                "hit_rate": hit_rate,
                "mrr": round(mrr, 4),
                "precision_at_k": round(precision, 4)
            })

        if evaluated == 0:
            return {"avg_hit_rate": 0.0, "avg_mrr": 0.0, "avg_precision": 0.0,
                    "total_evaluated": 0, "per_case": []}

        return {
            "avg_hit_rate": round(total_hit_rate / evaluated, 4),
            "avg_mrr": round(total_mrr / evaluated, 4),
            "avg_precision_at_k": round(total_precision / evaluated, 4),
            "total_evaluated": evaluated,
            "per_case": per_case
        }
