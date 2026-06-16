# Báo cáo Cá nhân - [Họ và Tên]

> **Điền đầy đủ thông tin để được chấm điểm cá nhân (40 điểm)**

---

## Thông tin cá nhân

- **Họ tên**: [Nguyễn Thái Dương]
- **MSSV**: [2A202600547]
- **Vai trò trong nhóm**: [Ví dụ: Multi-Judge Engine Developer, SDG Lead, DevOps/Analyst]
- **Thời gian đóng góp**: ~X giờ

---

## 1. Đóng góp kỹ thuật (Engineering Contribution)

### Module tôi chịu trách nhiệm chính:
- **[Tên module]** (`engine/llm_judge.py`, ...): Mô tả ngắn gọn những gì bạn đã làm

### Git Commits của tôi:
```
git log --author="[duongnt]" --oneline
```
*(Copy output vào đây)*

### Chi tiết kỹ thuật đã implement:
1. **[Feature 1]**: Mô tả kỹ thuật, quyết định thiết kế và lý do
2. **[Feature 2]**: ...
3. **[Feature 3]**: ...

### Thách thức kỹ thuật gặp phải và cách giải quyết:
- **Vấn đề**: [Mô tả vấn đề cụ thể]
- **Nguyên nhân**: [Tại sao xảy ra]
- **Giải pháp**: [Cách đã giải quyết]
- **Kết quả**: [Outcome]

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

**Trong dự án này**: κ = X.XX → [Đánh giá]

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
**[Mô tả vấn đề]**

**Quá trình debug**:
1. Triệu chứng: ...
2. Hypothesis: ...
3. Thử nghiệm: ...
4. Kết quả: ...
5. Giải pháp cuối cùng: ...

### Điều tôi học được từ bài lab này:
1. ...
2. ...
3. ...

---

## 4. Tự đánh giá

| Tiêu chí | Tự chấm | Lý do |
|----------|:---:|---|
| Engineering Contribution | X/15 | ... |
| Technical Depth | X/15 | ... |
| Problem Solving | X/10 | ... |
| **Tổng** | **X/40** | |
