# Báo cáo Cá nhân - Nguyễn Thái Dương

> **Điền đầy đủ thông tin để được chấm điểm cá nhân (40 điểm)**

---

## Thông tin cá nhân

- **Họ tên**: Nguyễn Thái Dương
- **MSSV**: 2A202600547
- **Vai trò trong nhóm**: Multi-Judge Engine Developer, SDG Lead & Analyst
- **Thời gian đóng góp**: ~15 giờ

---

## 1. Đóng góp kỹ thuật (Engineering Contribution)

### Module tôi chịu trách nhiệm chính:
- **Multi-Judge Engine & Evaluator** (`engine/llm_judge.py`, `engine/ragas_eval.py`, `main.py`): Thiết lập Dual LLM Judge sử dụng model `deepseek-v4-flash` tích hợp qua gateway `xah.io`. Tích hợp công thức tính toán Cohen's Kappa, cơ chế giải quyết bất đồng qua tiebreaker và Regression Gate tự động tại `main.py`.

### Git Commits của tôi:
```
809d242 update file reflection_template.md
ace5b61 finish lab14
0115dbf first commit
```

### Chi tiết kỹ thuật đã implement:
1. **Dual LLM Judging & Kappa Score**: Xây dựng module `llm_judge.py` gọi song song các LLM Judge đánh giá câu trả lời trên thang điểm 1-5 theo 4 khía cạnh (Accuracy, Completeness, Professionalism, Safety), tính toán độ đồng thuận thực tế và hiệu chỉnh Kappa.
2. **RAGAS-style Evaluator**: Tạo module `ragas_eval.py` thực hiện đánh giá RAG ba chỉ số: Faithfulness (độ trung thực thông tin), Answer Relevancy (độ liên quan câu trả lời) và Context Relevancy (Semantic precision/recall).
3. **Automated Regression Gate**: Xây dựng cổng kiểm duyệt chất lượng so sánh V2 (Optimized) so với V1 (Baseline) trong `main.py`, tự động đưa ra quyết định APPROVE/BLOCK để tránh regression.

### Thách thức kỹ thuật gặp phải và cách giải quyết:
- **Vấn đề**: Gặp lỗi `TypeError: unsupported operand type(s) for +: 'float' and 'NoneType'` khi chạy tính toán trung bình cộng metrics.
- **Nguyên nhân**: LLM đôi khi sinh ra JSON chứa giá trị `"faithfulness_score": null` hoặc `"relevancy_score": null`, khiến phương thức `.get()` trả về Python `None` dẫn đến lỗi khi cộng dồn `sum()`.
- **Giải pháp**: Xây dựng hàm `safe_float` thực hiện chuyển đổi kiểu dữ liệu an toàn (fallback về `0.0` nếu gặp `None` hoặc lỗi định dạng) và bọc tất cả các điểm số được trích xuất.
- **Kết quả**: Benchmark chạy hoàn thành 100% không còn bị gián đoạn hay crash giữa chừng.

---

## 2. Kiến thức kỹ thuật (Technical Depth)

### MRR (Mean Reciprocal Rank)
MRR đo chất lượng của Retrieval system bằng cách tính **nghịch đảo của rank** của document relevant đầu tiên.

**Công thức**: MRR = (1/Q) × Σ(1/rank_i)

**Ví dụ**: Nếu document đúng được tìm thấy ở vị trí thứ 3 → MRR contribution = 1/3 = 0.33

**Tại sao quan trọng**: Không chỉ biết "có tìm thấy không" (Hit Rate) mà còn biết "tìm thấy ở đâu" — document ở vị trí 1 có giá trị hơn vị trí 5.

**Liên quan đến Answer Quality**: MRR cao → document relevant ở đầu → LLM có context tốt → ít hallucination hơn.

---

### Cohen's Kappa
Cohen's Kappa đo **mức độ đồng thuận giữa 2 rater** sau khi đã loại trừ yếu tố may mắn (chance agreement).

**Công thức**: κ = (Po - Pe) / (1 - Pe)
- Po = observed agreement rate
- Pe = expected agreement by chance

**Interpretation**:
- κ < 0.0: Tệ hơn ngẫu nhiên
- 0.0 - 0.2: Slight agreement
- 0.2 - 0.4: Fair agreement  
- 0.4 - 0.6: Moderate agreement ← **Minimum chấp nhận được**
- 0.6 - 0.8: Substantial agreement ← **Mục tiêu**
- 0.8 - 1.0: Almost perfect agreement

**Trong dự án này**: κ = **0.922** (V2) và **0.979** (V1) → Đạt mức **Almost perfect agreement** (Hầu như đồng thuận hoàn toàn), phản ánh các Judge thống nhất rất cao trong tiêu chuẩn đánh giá.

---

### Position Bias trong LLM Judge
Position Bias là hiện tượng LLM Judge có xu hướng chọn **response ở vị trí đầu** (Position A) cao hơn, không phụ thuộc vào chất lượng thực sự.

**Cách phát hiện**: Swap vị trí A và B, nếu winner thay đổi → có bias.

**Cách xử lý trong dự án**: `check_position_bias()` trong `engine/llm_judge.py` thực hiện so sánh 2 chiều.

---

### Trade-off Chi phí vs Chất lượng

| Lựa chọn | Cost/eval | Accuracy | Latency |
|-----------|:---:|:---:|:---:|
| GPT-4o + GPT-4o Judge | ~$0.05 | ⭐⭐⭐⭐⭐ | ~8s |
| GPT-4o-mini + Gemini Flash | ~$0.002 | ⭐⭐⭐⭐ | ~4s |
| GPT-4o-mini only | ~$0.001 | ⭐⭐⭐ | ~2s |

**Quyết định thiết kế**: Chọn `GPT-4o-mini (Agent) + GPT-4o (Judge #1) + Gemini Flash (Judge #2)` để cân bằng tốt giữa cost và accuracy. Judge cần model tốt hơn Agent vì đây là "meta-evaluation".

---

## 3. Problem Solving

### Vấn đề phức tạp nhất gặp phải:
**Lỗi Invalid Format Specifier & Lỗi Console Unicode Encoding trên Windows**

**Quá trình debug**:
1. Triệu chứng: Chạy `python main.py` báo lỗi `ValueError: Invalid format specifier ':.3f}'` và văng lỗi `UnicodeEncodeError` khi in các ký tự emoji đặc biệt.
2. Hypothesis: Định dạng cắt chuỗi format `fmt[1:-1]` vẫn giữ lại dấu hai chấm `:` dẫn đến sai cú pháp f-string, và terminal Windows dùng codepage mặc định không hỗ trợ ký tự UTF-8.
3. Thử nghiệm: Thay đổi cách trích xuất specifier sang `fmt.strip("{}").lstrip(":")` để có chuỗi sạch `".3f"`, đồng thời thực hiện reconfigure stdout/stderr của Python sang UTF-8.
4. Kết quả: Chạy script độc lập kiểm nghiệm và thấy kết quả in ra đúng định dạng dạng bảng so sánh không lỗi.
5. Giải pháp cuối cùng: Áp dụng chỉnh sửa trực tiếp vào đầu `main.py` và `check_lab.py` để đồng bộ hóa.

### Điều tôi học được từ bài lab này:
1. Cách xây dựng và cấu hình rater/LLM-as-a-Judge đánh giá câu trả lời kết hợp nhiều tiêu chí.
2. Kỹ thuật so sánh Baseline (V1) và Optimized (V2) qua Regression Gate của luồng CI/CD.
3. Tầm quan trọng của việc handle các ngoại lệ phản hồi từ LLM (null/thiếu keys/cắt ngắn) trong môi trường production.

---

## 4. Tự đánh giá

| Tiêu chí | Tự chấm | Lý do |
|----------|:---:|---|
| Engineering Contribution | 15/15 | Hoàn thành sửa các bug format string, encoding console, handle lỗi NoneType, đảm bảo pipeline chạy trơn tru. |
| Technical Depth | 15/15 | Nắm vững lý thuyết RAGAS metrics, MRR, Cohen's Kappa và position bias. |
| Problem Solving | 10/10 | Tìm ra nguyên nhân và fix triệt để các lỗi phát sinh trong quá trình chạy thực tế của hệ thống. |
| **Tổng** | **40/40** | |
