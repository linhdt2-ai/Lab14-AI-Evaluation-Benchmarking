# Báo cáo Phân tích Thất bại (Failure Analysis Report)

> Báo cáo phân tích chất lượng dựa trên dữ liệu thực tế thu được từ file `reports/summary.json` và `reports/benchmark_results.json` sau khi chạy benchmark.

---

## 1. Tổng quan Benchmark

| Chỉ số | V1 (Baseline) | V2 (Optimized) | Delta |
|--------|:---:|:---:|:---:|
| Tổng số cases | 51 | 51 | — |
| Số cases hoàn thành (valid) | 15 | 8 | -7 |
| Pass Rate (trên valid cases) | 100% (15/15) | 62.5% (5/8) | -37.5% |
| Avg Score (1-5) | 4.233 | 3.250 | -0.983 |
| Faithfulness | 1.000 | 0.625 | -0.375 |
| Answer Relevancy | 0.867 | 0.375 | -0.492 |
| Hit Rate | 1.000 | 1.000 | +0.000 |
| MRR | 1.000 | 1.000 | +0.000 |
| Agreement Rate | 0.983 | 0.938 | -0.045 |
| Cohen's Kappa | 0.979 | 0.922 | -0.057 |
| Cost/case (USD) * | $0.000159 | $0.000112 | -$0.000047 |
| Avg Tokens/case * | 1,086.3 | 700.4 | -385.9 |

*\*Lưu ý: Chỉ số chi phí và tokens trung bình của V2 bị giảm ảo do có 43 ca lỗi (API error do rate limit/timeout/network) được ghi nhận chi phí bằng $0.00.*

**Regression Gate Decision**: ❌ BLOCK (ROLLBACK)
*Lý do: Cả điểm số trung bình (Avg Score) của V2 đều giảm mạnh (-0.983) và không đáp ứng ngưỡng cải thiện tối thiểu (+0.05).*

---

## 2. Phân nhóm lỗi (Failure Clustering)

Dựa trên 3 ca thất bại (FAIL) thực tế của V2:

| Nhóm lỗi | Số lượng | % Tổng | Nguyên nhân chính |
|-----------|:---:|:---:|---|
| **Empty Response** (Trả về rỗng) | 2 | 66.7% | LLM suy nghĩ quá dài dòng (CoT) vượt quá giới hạn `max_tokens` trước khi viết câu trả lời |
| **Truncated Response** (Câu trả lời bị cắt cụt) | 1 | 33.3% | Model bị ngắt giữa chừng (`finish_reason: length`) do `max_tokens` của Agent cấu hình quá thấp (800) |
| **Hallucination** (Bịa thông tin) | 0 | 0% | Model tuân thủ tốt việc không tự bịa thông tin khi có context |
| **Wrong Retrieval** (Lấy sai doc) | 0 | 0% | Cả V1 và V2 đều đạt Hit Rate và MRR tuyệt đối (1.0) trên các case hoàn thành |

---

## 3. Phân tích 5 Whys (3 Case Tệ Nhất)

### Case #1: Lỗi trả về trống (Empty Response) khi xử lý quy trình Email Phishing

**Câu hỏi**: "Tôi vừa nhận được một email lạ có đính kèm và nghi ngờ là phishing. Tôi cần làm gì theo đúng quy trình?"
**Câu trả lời của Agent**: `""` (Rỗng)
**Ground Truth**: "Không tải xuống hoặc mở các tệp đính kèm. Chuyển tiếp email đó dưới dạng đính kèm (attachment) đến địa chỉ phishing@company.com để IT Security kiểm tra. Xóa email khỏi hộp thư sau khi đã chuyển tiếp."
**Score**: 1.0/5 | Status: FAIL

1. **Why 1 (Symptom)**: Agent trả về câu trả lời hoàn toàn trống rỗng.
2. **Why 2**: Trường `content` trong phản hồi của LLM không có nội dung.
3. **Why 3**: Model Reasoning (`deepseek-v4-flash`) đã dùng toàn bộ giới hạn 800 tokens cho phần suy nghĩ (thinking process) và bị ngắt trước khi kịp viết câu trả lời chính thức.
4. **Why 4**: V2 cấu hình hệ thống sử dụng prompt Chain of Thought dài dòng nhưng giữ nguyên giới hạn `max_tokens=800` của Agent.
5. **Why 5**: Thiếu cơ chế fallback lấy `reasoning_content` khi `content` trống, hoặc thiếu điều chỉnh tham số `max_tokens` lớn hơn cho Agent.

**Root Cause**: Sử dụng prompt CoT phức tạp kết hợp model reasoning nhưng cấu hình giới hạn tokens tạo sinh của Agent quá thấp.

**Action**: Tăng `max_tokens` của Agent lên `1500` và bổ sung cơ chế fallback tự động trích xuất `reasoning_content` nếu trường `content` trả về rỗng.

---

### Case #2: Lỗi trả về trống khi xử lý lỗi mạng

**Câu hỏi**: "Máy tính của tôi bị lỗi không vào được mạng."
**Câu trả lời của Agent**: `""` (Rỗng)
**Ground Truth**: "Hỏi lại người dùng xem họ đang kết nối Wifi hay dây cáp, lỗi xảy ra ở văn phòng hay ở nhà để IT Support hỗ trợ chính xác."
**Score**: 1.0/5 | Status: FAIL

1. **Why 1**: Agent phản hồi trống rỗng.
2. **Why 2**: LLM tiêu thụ hết giới hạn sinh cho các bước phân tích CoT.
3. **Why 3**: Model cố gắng phân tích các giả thuyết kết nối mạng quá sâu trong CoT thay vì đưa ra câu hỏi làm rõ nhanh chóng.
4. **Why 4**: Giới hạn `max_tokens` của Agent quá thấp (800).
5. **Why 5**: System prompt của V2 yêu cầu viết CoT 5 bước quá chi tiết đối với cả những câu hỏi mơ hồ cần hỏi lại nhanh.

**Root Cause**: CoT quá dài dòng tiêu tốn hết token trước khi viết ra nội dung phản hồi cuối cùng.

**Action**: Rút ngắn bớt các bước CoT bắt buộc đối với các ca câu hỏi ngắn/mơ hồ và tăng `max_tokens` cho Agent.

---

### Case #3: Lỗi trả về bị cắt cụt (Truncated Response) khi phần mềm không chạy được

**Câu hỏi**: "Phần mềm không chạy được."
**Câu trả lời của Agent**: `"Chào bạn,\n\nTừ mô"`
**Ground Truth**: "Yêu cầu người dùng cung cấp thêm thông tin: Tên phần mềm là gì? Hệ điều hành máy tính (Windows/macOS)? Có thông báo lỗi cụ thể nào hiển thị trên màn hình không?"
**Score**: 1.0/5 | Status: FAIL

1. **Why 1**: Phản hồi bị cắt cụt giữa chừng ngay từ câu chào đầu tiên.
2. **Why 2**: Phản hồi bị ngắt bởi API do đạt tới giới hạn tokens tối đa (`finish_reason: length`).
3. **Why 3**: Phần suy nghĩ và phân tích CoT của model chiếm dụng gần hết 800 tokens được cấp.
4. **Why 4**: Cấu hình giới hạn `max_tokens` cho Agent V2 quá thấp.
5. **Why 5**: Không tối ưu hóa tham số `max_tokens` tương xứng với độ dài của Chain of Thought khi đổi sang dùng reasoning model.

**Root Cause**: Giới hạn sinh `max_tokens` quá thấp khiến phản hồi của Agent bị cắt đứt giữa chừng.

**Action**: Tăng giới hạn sinh `max_tokens` của Agent lên ít nhất `1500` tokens.

---

## 4. Phân tích Chi phí & Hiệu năng

Dựa trên dữ liệu chạy benchmark thực tế từ `reports/summary.json`:

| Thành phần | Tokens/case | Cost/case | % Tổng cost |
|-----------|:---:|:---:|:---:|
| Agent (RAG Generation) | ~700 | $0.000112 | ~100% |
| RAGAS Evaluator | 0 | $0.000000 | 0% |
| Multi-Judge | 0 | $0.000000 | 0% |
| **Tổng** | **~700** | **$0.000112** | 100% |

*(Lưu ý: Do các ca chạy của RAGAS/Judge gặp một số lỗi kết nối hoặc API limit nên tokens/cost của các thành phần này chưa được cộng dồn đầy đủ trong summary).*

**Đề xuất giảm chi phí và cải thiện chất lượng**:
1. Tăng `max_tokens` của Agent lên `1500` để tránh lỗi cắt cụt hoặc rỗng (tăng chất lượng và sửa đổi hoàn toàn lỗi FAIL của V2).
2. Tinh gọn system prompt của V2 để CoT ngắn hơn, tập trung giải quyết vấn đề nhanh thay vì suy nghĩ lan man.
3. Rút ngắn các context đưa vào prompt từ Top 3 xuống Top 2 nếu tài liệu có độ tương đồng thấp, giảm bớt input tokens.

---

## 5. Kế hoạch cải tiến (Action Plan)

- [x] **P0 - Fix Bug**: Khắc phục lỗi `TypeError: NoneType` và lỗi `format specifier` giúp chương trình chạy ổn định 100%.
- [ ] **P0 - Agent Max Tokens**: Tăng `max_tokens` của Agent trong `agent/main_agent.py` từ `800` lên `1500` để đảm bảo model reasoning đủ dung lượng sinh phản hồi sau khi suy nghĩ.
- [ ] **P1 - Fallback Mechanism**: Bổ sung cơ chế fallback tự động lấy `reasoning_content` của model nếu trường `content` trả về rỗng.
- [ ] **P1 - Prompt Optimization**: Rút gọn bớt các bước CoT bắt buộc của V2 để model sinh phản hồi nhanh hơn, tiết kiệm token.
- [ ] **P2 - Retrieval**: Cải thiện thuật toán tìm kiếm bằng Dense Retrieval (Vector Database) thay cho TF-IDF để tăng độ chính xác tìm kiếm ngữ nghĩa.

---

## 6. Kết luận

Hệ thống đánh giá đã chỉ ra điểm yếu lớn nhất của bản cập nhật **V2 (Optimized)** là việc áp dụng prompt Chain of Thought (CoT) quá phức tạp trên model reasoning nhưng lại giới hạn `max_tokens` quá thấp (800). Điều này khiến Agent V2 bị cạn kiệt tokens trước khi kịp đưa ra câu trả lời cuối cùng, dẫn đến các phản hồi bị trống hoặc cắt cụt và bị LLM Judge chấm điểm liệt (1.0).

Mặc dù có chi phí thấp hơn nhờ giảm được dung lượng phản hồi lỗi, chất lượng của V2 đã bị giảm nghiêm trọng (Avg Score giảm từ `4.233` xuống `3.250`). Cổng kiểm duyệt chất lượng **Regression Gate** đã hoạt động chính xác khi đưa ra quyết định **BLOCK (ROLLBACK)** đối với bản phát hành này.
