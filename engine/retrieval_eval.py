"""
Retrieval Evaluator - Tính Hit Rate và MRR (Mean Reciprocal Rank).
"""

from typing import List, Dict


class RetrievalEvaluator:
    def __init__(self):
        pass

    def calculate_hit_rate(
        self, expected_ids: List[str], retrieved_ids: List[str], top_k: int = 3
    ) -> float:
        """
        Hit Rate@K: 1.0 nếu ít nhất 1 expected_id nằm trong top_k retrieved_ids.
        Với adversarial cases (expected_ids rỗng): trả về 1.0 nếu retrieved_ids cũng rỗng hoặc không match.
        """
        if not expected_ids:
            # Adversarial case: không có expected_ids, không đánh giá retrieval
            return None
        top_retrieved = retrieved_ids[:top_k]
        hit = any(doc_id in top_retrieved for doc_id in expected_ids)
        return 1.0 if hit else 0.0

    def calculate_mrr(
        self, expected_ids: List[str], retrieved_ids: List[str]
    ) -> float:
        """
        Mean Reciprocal Rank: 1/rank của expected_id đầu tiên được tìm thấy.
        MRR = 0.0 nếu không tìm thấy hoặc expected_ids rỗng.
        """
        if not expected_ids:
            return None
        for i, doc_id in enumerate(retrieved_ids):
            if doc_id in expected_ids:
                return 1.0 / (i + 1)
        return 0.0

    def calculate_precision_at_k(
        self, expected_ids: List[str], retrieved_ids: List[str], top_k: int = 3
    ) -> float:
        """Precision@K: Tỉ lệ documents relevant trong top-K."""
        if not expected_ids or not retrieved_ids:
            return None
        top_retrieved = retrieved_ids[:top_k]
        relevant_count = sum(1 for doc_id in top_retrieved if doc_id in expected_ids)
        return relevant_count / len(top_retrieved)

    async def evaluate_batch(self, dataset: List[Dict]) -> Dict:
        """
        Chạy Retrieval Eval cho toàn bộ dataset.
        Dataset phải có trường 'expected_retrieval_ids' và 'retrieved_ids' (từ agent).

        Note: Gọi hàm này SAU KHI đã chạy agent để có 'retrieved_ids'.
        """
        hit_rates = []
        mrr_scores = []
        precision_scores = []

        worst_cases = []
        failed_cases = 0

        for case in dataset:
            expected = case.get("expected_retrieval_ids", [])
            retrieved = case.get("retrieved_ids", [])

            hit_rate = self.calculate_hit_rate(expected, retrieved)
            mrr = self.calculate_mrr(expected, retrieved)
            precision = self.calculate_precision_at_k(expected, retrieved)

            if hit_rate is not None:
                hit_rates.append(hit_rate)
            if mrr is not None:
                mrr_scores.append(mrr)
            if precision is not None:
                precision_scores.append(precision)

            # Track worst cases
            if hit_rate is not None and hit_rate == 0.0:
                failed_cases += 1
                worst_cases.append({
                    "question": case.get("question", "")[:100],
                    "expected_ids": expected,
                    "retrieved_ids": retrieved,
                    "mrr": mrr,
                })

        avg_hit_rate = sum(hit_rates) / len(hit_rates) if hit_rates else 0.0
        avg_mrr = sum(mrr_scores) / len(mrr_scores) if mrr_scores else 0.0
        avg_precision = sum(precision_scores) / len(precision_scores) if precision_scores else 0.0

        return {
            "avg_hit_rate": round(avg_hit_rate, 4),
            "avg_mrr": round(avg_mrr, 4),
            "avg_precision_at_3": round(avg_precision, 4),
            "total_evaluated": len(hit_rates),
            "failed_retrievals": failed_cases,
            "success_rate": round(1.0 - failed_cases / len(hit_rates), 4) if hit_rates else 0.0,
            "worst_cases": worst_cases[:5],  # Top 5 worst
        }
