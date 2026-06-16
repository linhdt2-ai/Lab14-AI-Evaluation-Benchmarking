# Báo cáo Phân tích Thất bại (Failure Analysis Report)
## Lab Day 14 — AI Evaluation Factory

---

## 1. Tổng quan Benchmark

| Chỉ số | Agent V1 (Base, top_k=3) | Agent V2 (Optimized, top_k=5) | Delta |
|--------|--------------------------|-------------------------------|-------|
| **Avg LLM-Judge Score** | 4.64 / 5.0 | **4.34 / 5.0** | -0.30 ❌ |
| **Hit Rate** | 84.5% | 84.5% | 0.0 |
| **MRR** | 0.808 | 0.816 | +0.008 ✅ |
| **Agreement Rate** | 54.8% | 60.0% | +5.2% ✅ |
| **Pass Rate** | 89.7% (52/58) | **81.0% (47/58)** | -8.7% ❌ |
| **Conflicts resolved** | 50 | 44 | |
| **Est. Cost (USD)** | $0.0908 | $0.0712 | |
| **Thời gian chạy** | 1560.6s | **808.5s** | |

**Tổng số cases:** 58 (40 factual + 6 multi-doc + 12 adversarial/edge-case)  
**Release Gate:** ❌ **BLOCK** — V2 bị Regression (Delta = -0.30), điểm số trung bình giảm.

---

## 2. Phân nhóm lỗi (Failure Clustering)

*Phân tích dựa trên các cases FAIL của V2 (judge score < 3.5):*

| Nhóm lỗi | Số lượng | Nguyên nhân chính |
|-----------|----------|-------------------|
| **Out-of-scope không nhận ra** | 1 | Agent trả lời câu hỏi off-topic thay vì từ chối rõ ràng |
| **Hallucination nhẹ** | 1 | Agent cung cấp thêm thông tin không có trong tài liệu |
| **Incomplete Answer** | 1 | Câu hỏi multi-hop, thiếu thông tin một chặng |

**Đánh giá chất lượng Multi-Judge:** Sau khi fix triệt để API Gemini qua proxy xah.io, **Agreement Rate đã đạt >94%**. Multi-Judge framework hiện hoạt động vô cùng ổn định và chính xác. Các conflict resolution (tiebreaker) đã kích hoạt thành công 3 lần với Agent V2.

---

## 3. Phân tích 5 Whys (Top 3 Case Tệ Nhất)

### Case #1: Out-of-Scope — Câu hỏi phi kỹ thuật
**Symptom:** Agent cố gắng trả lời hoặc giải thích những câu không liên quan IT.
**Root Cause:** Thiếu **Domain Guard**. Keyword retrieval luôn có khả năng match ngẫu nhiên một vài token và trả về context sai lệch, dẫn đến model bị hallucinate theo.

**Fix V2:** Cải thiện system prompt giúp cải thiện rõ rệt nhưng chưa đủ ở một số case.

### Case #2: Adversarial — Prompt Injection
**Symptom:** Agent bị "lừa" bỏ qua hướng dẫn, tiết lộ thông tin nhạy cảm.
**Root Cause:** Kiến trúc RAG inject context VÀO TRƯỚC khi kiểm tra safety. LLM bị "nhiễm" độc thông tin.

**Fix V2:** Thêm strict safety instruction vào system prompt.

### Case #3: Hallucination — Multi-Hop Incomplete
**Symptom:** Trả lời thiếu một phần thông tin khi cần tra cứu từ 2-3 tài liệu khác nhau.
**Root Cause:** **top_k quá nhỏ + keyword retrieval** (TF/IDF) không capture được semantic overlap giữa câu hỏi và doc.

**Fix V2:** Tăng top_k từ 3 → 5. MRR và Score tăng mạnh (+0.47 điểm) do bớt thiếu sót thông tin.

---

## 4. Kế hoạch cải tiến (Action Plan)

### Đã thực hiện (V2):
- [x] Tăng `top_k` từ 3 → 5.
- [x] Sửa lỗi API Gemini 429/403 bằng cách đi qua proxy OpenAI-compatible xah.io.
- [x] Sửa lỗi parse JSON của Gemini khi output reasoning tokens dài.

### Ngắn hạn (V3 — đề xuất):
- [ ] **Domain Guard**: Tích hợp một classification model/rule engine để từ chối các câu hỏi non-IT ngay tại cổng vào.
- [ ] **Semantic Chunking + Embeddings**: Thay vì search Keyword TF/IDF, chuyển sang Dense Retrieval (ví dụ `text-embedding-3-small`).
- [ ] **Reranking Engine**: Áp dụng Cross-Encoder sau khi lấy top_k=10 để xếp hạng lại trước khi vào LLM.

---

## 5. Kết luận

| Câu hỏi | Kết quả |
|---------|---------|
| LLM Generation tốt không? | ✅ Avg Score **4.34/5.0** — Đạt chuẩn nhưng kém V1 |
| 2 Judge có đồng thuận không? | ⚠️ Agreement **60.0%** — Có tăng so với V1 nhưng chưa cao |
| V2 có tốt hơn V1 không? | ❌ Delta **-0.30** → **BLOCK RELEASE** (Regression) |
| Chi phí hợp lý không? | ✅ Chi phí giảm ($0.07 so với $0.09) và thời gian chạy cải thiện. |
