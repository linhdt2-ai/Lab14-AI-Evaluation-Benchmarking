# Báo cáo Phân tích Thất bại (Failure Analysis Report)

> **Hướng dẫn**: Điền vào các mục sau SAU KHI đã chạy `python main.py` và có kết quả thực tế.
> Dữ liệu lấy từ `reports/benchmark_results.json` và `reports/summary.json`.

---

## 1. Tổng quan Benchmark

| Chỉ số | V1 (Baseline) | V2 (Optimized) | Delta |
|--------|:---:|:---:|:---:|
| Tổng số cases | 50+ | 50+ | — |
| Pass Rate | X% | X% | +X% |
| Avg Score (1-5) | X.XX | X.XX | +X.XX |
| Faithfulness | 0.XX | 0.XX | +X.XX |
| Answer Relevancy | 0.XX | 0.XX | +X.XX |
| Hit Rate | 0.XX | 0.XX | +X.XX |
| MRR | 0.XX | 0.XX | +X.XX |
| Agreement Rate | 0.XX | 0.XX | — |
| Cohen's Kappa | 0.XX | 0.XX | — |
| Cost/case (USD) | $X.XXXXX | $X.XXXXX | — |

**Regression Gate Decision**: ✅ APPROVE / ❌ BLOCK

---

## 2. Phân nhóm lỗi (Failure Clustering)

| Nhóm lỗi | Số lượng | % Tổng | Nguyên nhân chính |
|-----------|:---:|:---:|---|
| Hallucination (bịa thông tin) | X | X% | Retriever lấy sai context, LLM tự suy diễn |
| Incomplete Answer (thiếu thông tin) | X | X% | Chunking quá hẹp, thiếu context |
| Out-of-scope (không từ chối) | X | X% | System prompt chưa rõ ràng về phạm vi |
| Wrong Retrieval (lấy sai doc) | X | X% | TF-IDF không xử lý tốt câu hỏi ngữ nghĩa |
| Tone/Format Error | X | X% | Thiếu hướng dẫn format trong prompt |

---

## 3. Phân tích 5 Whys (3 Case Tệ Nhất)

### Case #1: [Mô tả ngắn - ví dụ: "Câu hỏi về số điện thoại IT"]

**Câu hỏi**: ...
**Câu trả lời của Agent**: ...
**Ground Truth**: ...
**Score**: X/5 | Status: FAIL

1. **Why 1 (Symptom)**: Agent cung cấp thông tin sai về số điện thoại IT Support.
2. **Why 2**: LLM sinh ra thông tin không có trong context được cung cấp (Hallucination).
3. **Why 3**: TF-IDF retriever không tìm được document chứa số điện thoại đúng.
4. **Why 4**: Document `doc_009` (Jira Helpdesk) chứa số điện thoại nhưng cosine similarity quá thấp với câu hỏi.
5. **Why 5**: TF-IDF không capture được semantic similarity — "số điện thoại" và "hotline" có nghĩa giống nhau nhưng khác từ.

**Root Cause**: TF-IDF retrieval không xử lý được synonym và semantic equivalence. Cần chuyển sang embedding-based retrieval (Dense Retrieval).

**Action**: Implement sentence-transformers để tạo vector embeddings thay TF-IDF.

---

### Case #2: [Mô tả ngắn]

**Câu hỏi**: ...
**Score**: X/5 | Status: FAIL

1. **Why 1**: ...
2. **Why 2**: ...
3. **Why 3**: ...
4. **Why 4**: ...
5. **Why 5**: ...

**Root Cause**: ...
**Action**: ...

---

### Case #3: [Mô tả ngắn]

**Câu hỏi**: ...
**Score**: X/5 | Status: FAIL

1. **Why 1**: ...
2. **Why 2**: ...
3. **Why 3**: ...
4. **Why 4**: ...
5. **Why 5**: ...

**Root Cause**: ...
**Action**: ...

---

## 4. Phân tích Chi phí & Hiệu năng

| Thành phần | Tokens/case | Cost/case | % Tổng cost |
|-----------|:---:|:---:|:---:|
| Agent (RAG Generation) | X | $X.XXXXX | X% |
| RAGAS Evaluator | X | $X.XXXXX | X% |
| Multi-Judge (GPT-4o + Gemini) | X | $X.XXXXX | X% |
| **Tổng** | **X** | **$X.XXXXX** | 100% |

**Đề xuất giảm 30% chi phí**:
1. Dùng `gpt-4o-mini` thay `gpt-4o` cho RAGAS evaluation (ít ảnh hưởng accuracy, giảm ~70% cost RAGAS)
2. Dùng Gemini Flash cho Judge #2 (đã làm, tiết kiệm so với Claude)
3. Cache kết quả judge cho các câu hỏi giống nhau (semantic dedup trước khi eval)
4. Giảm max_tokens cho RAGAS từ 600 → 300 (đủ cho JSON output)

---

## 5. Kế hoạch cải tiến (Action Plan)

- [ ] **P0 - Retrieval**: Chuyển TF-IDF → Dense Retrieval (sentence-transformers `paraphrase-multilingual-mpnet-base-v2`)
- [ ] **P0 - Prompt**: Thêm few-shot examples vào V3 system prompt để giảm hallucination
- [ ] **P1 - Reranking**: Thêm Cross-encoder reranking sau retrieval để cải thiện MRR
- [ ] **P1 - Cost**: Optimize RAGAS dùng `gpt-4o-mini` (dự kiến giảm 40% total cost)
- [ ] **P2 - Chunking**: Với knowledge base thực, dùng Semantic Chunking thay Fixed-size
- [ ] **P2 - Monitoring**: Thêm real-time cost alert khi cost/case vượt ngưỡng

---

## 6. Kết luận

> Hệ thống đánh giá đã chứng minh được điểm yếu chính của Agent là **[...]**.
> V2 với Chain-of-Thought prompting cải thiện **[X%]** so với V1 baseline.
> Chi phí mỗi evaluation run là **$X.XX** cho 50 cases, tốc độ **X phút**.
> Kiến nghị: Ưu tiên cải thiện **Retrieval layer** trước khi tối ưu Generation.
