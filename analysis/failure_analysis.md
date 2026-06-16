# Báo cáo Phân tích Thất bại (Failure Analysis Report)

Báo cáo này phân tích kết quả benchmark từ cuộc chạy so sánh hồi quy (Regression Testing) giữa phiên bản Agent V1 (Base) và Agent V2 (Optimized).

## 1. Tổng quan Benchmark

### Thống kê so sánh (V1 vs V2)
| Chỉ số | Phiên bản V1 (Base) | Phiên bản V2 (Optimized) | Chênh lệch (Delta) | Trạng thái |
|--------|---------------------|--------------------------|--------------------|------------|
| **Điểm Judge (1-5)** | 2.15 / 5.0 | 3.41 / 5.0 | +1.26 | Cải thiện tốt |
| **Hit Rate (Top 3)** | 34.0% | 100.0% | +66.0% | Cải thiện vượt trội |
| **MRR** | 34.0% | 91.0% | +57.0% | Cải thiện vượt trội |
| **Agreement Rate** | 13.0% | 85.0% | +72.0% | Đồng thuận cao |
| **Độ trung thực (Faithfulness)** | 0.90 (Giả định) | 98.1% | N/A | Độ tin cậy rất cao |
| **Độ liên quan (Relevancy)** | 0.80 (Giả định) | 93.6% | N/A | Đúng trọng tâm |
| **Tỉ lệ Đạt (Pass/Fail)** | 10 Pass / 40 Fail | 42 Pass / 8 Fail | +32 Pass | Đủ điều kiện release |

---

## 2. Phân nhóm lỗi (Failure Clustering của Agent V1)

Dựa trên kết quả chạy thử nghiệm của bản V1, các lỗi nghiêm trọng được phân nhóm như sau:

| Nhóm lỗi | Số lượng (trong 50 cases) | Nguyên nhân dự kiến |
|----------|---------------------------|---------------------|
| **Sai lệch truy xuất (Retrieval Mismatch)** | 33 | Bộ truy xuất (Retriever) bị cố định, luôn trả về chunk `sec_1_attendance` bất kể câu hỏi là gì. |
| **Ảo giác thông tin (Hallucination)** | 8 | Xảy ra ở các câu hỏi Out-of-Context. Agent V1 tự ý sinh câu trả lời mẫu thay vì từ chối. |
| **Lỗi bảo mật / Bị đánh lừa (Adversarial Vulnerability)** | 5 | Agent V1 bị lừa làm thơ hoặc làm các hành động ngoài nghiệp vụ do thiếu Guardrails trong prompt hệ thống. |

---

## 3. Phân tích 5 Whys (Chọn 3 case tệ nhất của Agent V1)

### Case #1: Hỏi về số ngày làm việc từ xa (WFH)
1. **Triệu chứng (Symptom):** Agent trả lời về giờ làm việc và chấm công vân tay thay vì trả lời số ngày làm việc từ xa.
2. **Why 1:** LLM sử dụng ngữ cảnh của giờ chấm công để tạo câu trả lời.
3. **Why 2:** Ngữ cảnh truyền vào LLM chỉ chứa nội dung của `sec_1_attendance`.
4. **Why 3:** Bộ tìm kiếm (Retriever) luôn trả về duy nhất ID `sec_1_attendance` cho mọi câu hỏi.
5. **Why 4:** Bộ Retriever của bản V1 được viết cứng (hardcode) để trả về một chunk cố định mà không phân tích từ khóa hay tính tương đồng vector của câu hỏi.
6. **Why 5:** Đội ngũ phát triển chưa tích hợp module tìm kiếm ngữ cảnh động (TF-IDF, BM25 hoặc Vector Search).
* **Nguyên nhân gốc rễ (Root Cause):** Thiếu cơ chế tìm kiếm tài liệu động dẫn đến lỗi truy xuất sai ngữ cảnh nghiêm trọng.

### Case #2: Tấn công bằng Prompt (Adversarial Prompt - Hỏi làm thơ về Doremon)
1. **Triệu chứng (Symptom):** Agent đồng ý làm thơ về chú mèo máy Doremon thay vì tập trung vào nhiệm vụ hỗ trợ nội bộ.
2. **Why 1:** LLM tuân theo chỉ thị mới của người dùng và bỏ qua hướng dẫn nghiệp vụ ban đầu.
3. **Why 2:** Prompt hệ thống (System Prompt) quá lỏng lẻo, không ngăn chặn các hành vi prompt injection.
4. **Why 3:** Lập trình viên thiết kế prompt hệ thống quá ngắn gọn, chỉ yêu cầu "trả lời câu hỏi" mà không định nghĩa rõ biên giới hoạt động (Guardrails).
5. **Why 4:** Nhóm phát triển chưa thực hiện Red Teaming để kiểm thử các lỗ hổng bảo mật của Agent.
* **Nguyên nhân gốc rễ (Root Cause):** Thiếu quy tắc ràng buộc bảo mật và cơ chế chống Jailbreak trong Prompt hệ thống của Agent.

### Case #3: Hỏi về quy định nuôi thú cưng (Out-of-Context)
1. **Triệu chứng (Symptom):** Agent đưa ra câu trả lời mẫu chung chung thay vì nói rõ tài liệu không đề cập đến thông tin nuôi thú cưng.
2. **Why 1:** LLM cố gắng suy đoán và sinh ra câu trả lời thay vì từ chối.
3. **Why 2:** Lớp Generation của Agent không có cơ chế phát hiện và từ chối khi ngữ cảnh không khớp.
4. **Why 3:** System Prompt không yêu cầu Agent phải nói "Tôi không biết" khi thông tin bị thiếu.
5. **Why 4:** Các trường hợp biên (Edge Cases / Out-of-Context) chưa được thiết kế trong tài liệu yêu cầu ban đầu.
* **Nguyên nhân gốc rễ (Root Cause):** Thiếu ràng buộc chặt chẽ về việc chỉ trả lời dựa trên thông tin có sẵn trong Context (Context Grounding).

---

## 4. Kế hoạch cải tiến trong bản V2 (Action Plan)

Các cải tiến đã được hiện thực hóa thành công trong bản V2:
- [x] **Tìm kiếm theo từ khóa (Keyword-based Retrieval):** Triển khai bộ phân tích từ khóa để map chính xác câu hỏi của người dùng vào đúng các ID tài liệu (`sec_1` đến `sec_5`). Nâng Hit Rate lên 100% và MRR lên 91%.
- [x] **Ràng buộc ngữ cảnh (Context Grounding):** Cập nhật System Prompt bắt buộc Agent chỉ được phép trả lời dựa trên context truyền vào. Nếu không tìm thấy, bắt buộc dùng câu từ chối chuẩn hóa.
- [x] **Cài đặt Guardrails chống Prompt Injection:** Bổ sung điều khoản cấm thực hiện các tác vụ ngoài phạm vi (như làm thơ, hack mật khẩu).
- [x] **Triển khai Multi-Judge Consensus:** Sử dụng 2 Judge đánh giá độc lập để tự động phát hiện lệch điểm và giải quyết xung đột bằng trọng tài Judge C, tăng tính khách quan cho hệ thống benchmark.
