# Reflection — [Tên Sinh Viên]

## Lab Day 14: AI Evaluation Factory

**Ngày:** 17/06/2026  
**Họ và Tên:** Dương Thế Linh
**MSSV:** 2A202600914

---

## 1. Đóng góp cá nhân (Engineering Contribution)

> Mô tả cụ thể phần nào trong codebase bạn đã viết hoặc tham gia chính.

**Module chính tôi implement:**

- [x] `data/synthetic_gen.py` — Tạo Golden Dataset
- [x] `engine/llm_judge.py` — Multi-Judge Consensus Engine
- [x] `engine/retrieval_eval.py` — Retrieval Evaluation (Hit Rate, MRR)
- [x] `engine/runner.py` — Async Benchmark Runner
- [x] `main.py` — Orchestration và Release Gate
- [x] `analysis/failure_analysis.md` — Phân tích lỗi

**Git commits liên quan:**

- `[N/A]` — Hoàn thiện bài lab và đánh giá Agent V1, V2

---

## 2. Hiểu biết kỹ thuật (Technical Depth)

### MRR (Mean Reciprocal Rank) là gì?

> _Giải thích bằng lời của bạn..._

MRR đo lường khả năng retrieval bằng cách tính 1/rank của kết quả đúng đầu tiên.
Ví dụ: nếu tài liệu đúng nằm ở vị trí 2 → MRR = 0.5; vị trí 1 → MRR = 1.0.
MRR cao nghĩa là retriever luôn đưa tài liệu đúng lên đầu danh sách.

### Cohen's Kappa là gì? Tại sao cần nó?

> _Giải thích bằng lời của bạn..._

Cohen's Kappa đo mức độ đồng thuận giữa 2 rater, loại trừ yếu tố ngẫu nhiên.
Kappa = 1.0 → đồng ý hoàn toàn; Kappa = 0 → đồng ý chỉ do may mắn; Kappa < 0 → không đồng ý.
Cần Kappa để đánh giá xem 2 model Judge có thực sự đồng thuận hay chỉ tình cờ cùng điểm.

### Position Bias là gì? Cách phát hiện?

> _Giải thích bằng lời của bạn..._

Position Bias xảy ra khi LLM Judge cho điểm cao hơn cho response ở vị trí đầu tiên
bất kể chất lượng thực sự. Phát hiện bằng cách: chạy judge 2 lần với thứ tự A-B và B-A,
nếu kết quả thay đổi → có position bias.

### Trade-off Chi phí vs Chất lượng:

> _Giải thích bằng lời của bạn..._

- GPT-4o: chất lượng cao nhất nhưng đắt (~$5/1M tokens)
- GPT-4o-mini: 90% chất lượng với 5% chi phí ($0.30/1M tokens)
- Gemini Flash: rất rẻ ($0.075/1M tokens), phù hợp làm Judge thứ 2
- Chiến lược: dùng model rẻ cho eval thường xuyên, model đắt chỉ khi cần tiebreaker

---

## 3. Problem Solving

### Vấn đề gặp phải và cách giải quyết:

**Vấn đề 1:** Regression khi nâng cấp Agent (V2 điểm thấp hơn V1)

- **Triệu chứng:** Điểm số trung bình (Avg Score) giảm từ 4.64 (V1) xuống 4.34 (V2). Pass rate cũng giảm theo, dẫn đến Release Gate bị BLOCK.
- **Nguyên nhân gốc:** Khi tăng top_k từ 3 lên 5, mặc dù tài liệu đúng có thể nằm trong top nhưng độ nhiễu cũng tăng lên. LLM có hiện tượng lost in the middle hoặc bị bối rối bởi các thông tin không liên quan, khiến điểm sinh ra bị kém hơn so với V1.
- **Cách giải quyết:** Áp dụng Reranking bằng Cross-Encoder để sắp xếp lại độ ưu tiên thay vì chỉ phụ thuộc vào retrieve thô, từ đó tăng độ chính xác của các docs đầu vào.

**Vấn đề 2:** Tỷ lệ đồng thuận giữa hai Judge (Agreement Rate) thấp

- **Triệu chứng:** Tỷ lệ đồng thuận giữa hai mô hình đánh giá (Judge) chỉ đạt mức ~60%, dẫn đến một số lượng lớn các cases bị conflict (khoảng 44-50 cases).
- **Nguyên nhân gốc:** Prompt hoặc tiêu chí đánh giá cho Judge chưa thực sự chặt chẽ, dẫn đến mỗi Judge đánh giá một kiểu với những câu trả lời "suýt đúng" hoặc bị dài dòng.
- **Cách giải quyết:** Bổ sung One-shot hoặc Few-shot examples vào prompt của LLM Judge. Làm rõ hơn rubric về việc trừ điểm thế nào nếu thiếu thông tin, để 2 model thống nhất quan điểm đánh giá.

---

## 4. Học được gì?

> _Điều quan trọng nhất bạn học được từ lab này..._

1. **Retrieval là nền tảng**: Nếu retrieval sai → câu trả lời chắc chắn sai dù LLM mạnh đến đâu.
2. **Multi-Judge tăng độ tin cậy**: Một Judge duy nhất có thể bị bias; 2 Judge độc lập giúp phát hiện điểm yếu.
3. **Async là bắt buộc**: Sequential evaluation cho 50 cases mất >10 phút; Async giảm xuống <2 phút.
4. **Red Teaming quan trọng**: Các case adversarial phát hiện lỗ hổng mà test case thông thường bỏ qua.
