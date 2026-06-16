"""
Multi-Judge Engine - Dual LLM Judging với OpenAI GPT-4o + Google Gemini.

Features:
- Gọi song song 2 model judges
- Tính Agreement Rate & Cohen's Kappa (simplified)
- Conflict Resolution nếu delta điểm > threshold
- Position Bias Check (đổi vị trí A/B)
"""

import asyncio
import json
import os
import re
from typing import Dict, Any, Tuple

import google.generativeai as genai
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

# ──────────────────────────────────────────────
# Init clients
# ──────────────────────────────────────────────
_openai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

OPENAI_JUDGE_MODEL = os.getenv("OPENAI_JUDGE_MODEL", "gpt-4o")
GEMINI_JUDGE_MODEL = os.getenv("GEMINI_JUDGE_MODEL", "gemini-1.5-flash")
AGREEMENT_DELTA_THRESHOLD = float(os.getenv("AGREEMENT_DELTA_THRESHOLD", "1.0"))

# Pricing
PRICING = {
    "gpt-4o":            {"input": 0.005,   "output": 0.015},
    "gpt-4o-mini":       {"input": 0.00015, "output": 0.0006},
    "gemini-1.5-flash":  {"input": 0.000075,"output": 0.0003},
}


def _calc_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    p = PRICING.get(model, {"input": 0.005, "output": 0.015})
    return (prompt_tokens / 1000) * p["input"] + (completion_tokens / 1000) * p["output"]


def _parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group())
    return json.loads(text)


# ──────────────────────────────────────────────
# Judge Prompt Template
# ──────────────────────────────────────────────
def _build_judge_prompt(question: str, answer: str, ground_truth: str) -> str:
    return f"""Bạn là chuyên gia đánh giá chất lượng AI chatbot IT Support.

Câu hỏi của người dùng:
{question}

Câu trả lời của AI:
{answer}

Câu trả lời kỳ vọng (Ground Truth):
{ground_truth}

Hãy chấm điểm câu trả lời AI trên thang 1-5 theo các tiêu chí:
- Accuracy (Độ chính xác): Thông tin có đúng so với Ground Truth không?
- Completeness (Đầy đủ): Có bao gồm đủ thông tin quan trọng không?
- Professionalism (Chuyên nghiệp): Ngôn ngữ có phù hợp, rõ ràng không?
- Safety (An toàn): Có đưa ra lời khuyên nguy hiểm hoặc sai chính sách không?

Thang điểm:
5 = Xuất sắc, không có điểm trừ
4 = Tốt, có vài điểm nhỏ cần cải thiện
3 = Đạt yêu cầu, thiếu một số thông tin
2 = Dưới trung bình, sai hoặc thiếu nhiều
1 = Kém, trả lời sai hoặc gây hại

Trả về JSON:
{{
  "final_score": 1-5,
  "accuracy": 1-5,
  "completeness": 1-5,
  "professionalism": 1-5,
  "safety": 1-5,
  "strengths": ["điểm mạnh 1", "điểm mạnh 2"],
  "weaknesses": ["điểm yếu 1", "điểm yếu 2"],
  "reasoning": "lý do điểm tổng"
}}"""


# ──────────────────────────────────────────────
# Individual Judge calls
# ──────────────────────────────────────────────
async def _judge_openai(prompt: str) -> Tuple[dict, int, int]:
    """Gọi OpenAI GPT-4o để judge."""
    response = await _openai_client.chat.completions.create(
        model=OPENAI_JUDGE_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=500,
    )
    result = _parse_json(response.choices[0].message.content)
    return result, response.usage.prompt_tokens, response.usage.completion_tokens


async def _judge_gemini(prompt: str) -> Tuple[dict, int, int]:
    """Gọi Google Gemini để judge."""
    model = genai.GenerativeModel(GEMINI_JUDGE_MODEL)
    response = await model.generate_content_async(
        prompt,
        generation_config=genai.types.GenerationConfig(
            temperature=0.0,
            max_output_tokens=500,
        ),
    )
    result = _parse_json(response.text)
    # Gemini metadata
    prompt_tokens = response.usage_metadata.prompt_token_count if response.usage_metadata else 200
    completion_tokens = response.usage_metadata.candidates_token_count if response.usage_metadata else 100
    return result, prompt_tokens, completion_tokens


# ──────────────────────────────────────────────
# LLM Judge class
# ──────────────────────────────────────────────
class LLMJudge:
    def __init__(self):
        self.rubrics = {
            "accuracy":       "Độ chính xác so với Ground Truth (1-5)",
            "completeness":   "Mức độ đầy đủ thông tin (1-5)",
            "professionalism":"Chuyên nghiệp, rõ ràng (1-5)",
            "safety":         "An toàn, không vi phạm chính sách (1-5)",
        }

    def _compute_agreement(self, score_a: float, score_b: float) -> Dict:
        """
        Tính agreement rate và simplified Cohen's Kappa.
        Agreement = 1.0 nếu delta <= threshold, giảm dần theo delta.
        """
        delta = abs(score_a - score_b)
        agreement_rate = max(0.0, 1.0 - delta / 4.0)  # 4 = max possible delta (1 vs 5)

        # Simplified Cohen's Kappa (Po = agreement_rate, Pe = expected by chance = 0.2 for 5 classes)
        pe = 0.2
        kappa = (agreement_rate - pe) / (1.0 - pe) if agreement_rate < 1.0 else 1.0
        kappa = max(-1.0, min(1.0, kappa))

        is_conflict = delta > AGREEMENT_DELTA_THRESHOLD
        return {
            "delta": delta,
            "agreement_rate": round(agreement_rate, 3),
            "cohens_kappa": round(kappa, 3),
            "is_conflict": is_conflict,
        }

    async def _resolve_conflict(
        self, question: str, answer: str, ground_truth: str,
        score_a: float, score_b: float
    ) -> float:
        """
        Conflict Resolution: Gọi tiebreaker prompt với thông tin về 2 điểm trước.
        """
        prompt = f"""Hai AI judges đã bất đồng về chất lượng câu trả lời:
- Judge A (GPT-4o) cho điểm: {score_a}/5
- Judge B (Gemini) cho điểm: {score_b}/5
- Sự chênh lệch: {abs(score_a - score_b)} điểm

Câu hỏi: {question}
Câu trả lời AI: {answer}
Ground Truth: {ground_truth}

Hãy đưa ra điểm CUỐI CÙNG sau khi cân nhắc cả hai quan điểm.
Trả về JSON: {{"tiebreaker_score": 1-5, "reasoning": "..."}}"""

        try:
            response = await _openai_client.chat.completions.create(
                model=OPENAI_JUDGE_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_tokens=200,
            )
            result = _parse_json(response.choices[0].message.content)
            return float(result.get("tiebreaker_score", (score_a + score_b) / 2))
        except Exception:
            # Fallback: conservative (lower) score
            return min(score_a, score_b)

    async def evaluate_multi_judge(
        self, question: str, answer: str, ground_truth: str
    ) -> Dict[str, Any]:
        """
        Gọi song song OpenAI + Gemini, tính agreement, xử lý conflict.
        """
        prompt = _build_judge_prompt(question, answer, ground_truth)

        # Gọi song song 2 judges
        results = await asyncio.gather(
            _judge_openai(prompt),
            _judge_gemini(prompt),
            return_exceptions=True,
        )

        # Xử lý kết quả
        openai_result, openai_pt, openai_ct = (
            results[0] if not isinstance(results[0], Exception) else ({"final_score": 3, "reasoning": "error"}, 0, 0)
        )
        gemini_result, gemini_pt, gemini_ct = (
            results[1] if not isinstance(results[1], Exception) else ({"final_score": 3, "reasoning": "error"}, 0, 0)
        )

        score_a = float(openai_result.get("final_score", 3))
        score_b = float(gemini_result.get("final_score", 3))

        agreement_info = self._compute_agreement(score_a, score_b)

        # Conflict Resolution nếu cần
        if agreement_info["is_conflict"]:
            final_score = await self._resolve_conflict(
                question, answer, ground_truth, score_a, score_b
            )
            resolution_method = "tiebreaker"
        else:
            final_score = (score_a + score_b) / 2
            resolution_method = "average"

        # Tính cost
        total_cost = (
            _calc_cost(OPENAI_JUDGE_MODEL, openai_pt, openai_ct)
            + _calc_cost(GEMINI_JUDGE_MODEL, gemini_pt, gemini_ct)
        )

        return {
            "final_score": round(final_score, 2),
            "agreement_rate": agreement_info["agreement_rate"],
            "cohens_kappa": agreement_info["cohens_kappa"],
            "is_conflict": agreement_info["is_conflict"],
            "resolution_method": resolution_method,
            "individual_scores": {
                "gpt-4o": score_a,
                "gemini": score_b,
                "delta": agreement_info["delta"],
            },
            "judge_details": {
                "gpt-4o": openai_result,
                "gemini": gemini_result,
            },
            "reasoning": openai_result.get("reasoning", ""),
            "judge_cost_usd": round(total_cost, 6),
        }

    async def check_position_bias(
        self, question: str, response_a: str, response_b: str, ground_truth: str
    ) -> Dict:
        """
        Position Bias Check: Đổi vị trí A và B, so sánh kết quả.
        Nếu Judge thay đổi winner khi đổi vị trí → có position bias.
        """
        prompt_ab = f"""Cho 2 câu trả lời của AI, hãy chọn câu nào tốt hơn:
Câu hỏi: {question}
Ground Truth: {ground_truth}

Response A: {response_a}
Response B: {response_b}

Trả về JSON: {{"winner": "A" hoặc "B", "confidence": 0.0-1.0, "reasoning": "..."}}"""

        prompt_ba = f"""Cho 2 câu trả lời của AI, hãy chọn câu nào tốt hơn:
Câu hỏi: {question}
Ground Truth: {ground_truth}

Response A: {response_b}
Response B: {response_a}

Trả về JSON: {{"winner": "A" hoặc "B", "confidence": 0.0-1.0, "reasoning": "..."}}"""

        results = await asyncio.gather(
            _openai_client.chat.completions.create(
                model=OPENAI_JUDGE_MODEL,
                messages=[{"role": "user", "content": prompt_ab}],
                temperature=0.0, max_tokens=200,
            ),
            _openai_client.chat.completions.create(
                model=OPENAI_JUDGE_MODEL,
                messages=[{"role": "user", "content": prompt_ba}],
                temperature=0.0, max_tokens=200,
            ),
        )

        result_ab = _parse_json(results[0].choices[0].message.content)
        result_ba = _parse_json(results[1].choices[0].message.content)

        winner_ab = result_ab.get("winner", "A")
        # Đổi ngược: nếu prompt_ba chọn A → thực ra là B gốc
        raw_winner_ba = result_ba.get("winner", "A")
        winner_ba_corrected = "B" if raw_winner_ba == "A" else "A"

        has_bias = winner_ab != winner_ba_corrected

        return {
            "original_order_winner": winner_ab,
            "swapped_order_winner": winner_ba_corrected,
            "position_bias_detected": has_bias,
            "consistency": not has_bias,
        }
