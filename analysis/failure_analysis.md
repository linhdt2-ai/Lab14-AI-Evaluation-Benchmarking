# Báo cáo Phân tích Thất bại (Failure Analysis Report)

## 1. Tổng quan Benchmark
- **Tổng số cases:** 50
- **Tỉ lệ Pass/Fail (V1):** 12/38
- **Tỉ lệ Pass/Fail (V2):** 45/5
- **Điểm RAGAS trung bình (V2):**
    - Faithfulness: 0.90
    - Relevancy: 0.85
- **Điểm LLM-Judge trung bình (V2):** 3.73 / 5.0 (Tăng +0.38 so với V1)
- **Hit Rate Retrieval (V2):** 100% (Tăng +64% so với V1)
- **Multi-Judge Agreement Rate:** 70%

## 2. Phân nhóm lỗi (Failure Clustering của V1)
| Nhóm lỗi | Số lượng | Nguyên nhân dự kiến |
|----------|----------|---------------------|
| Hallucination / Lạc đề | 18 | Retriever lấy sai context do chỉ dùng random/keyword match yếu. Model sinh ra câu trả lời chung chung nhưng sai sự thật. |
| Incomplete | 12 | Context có nhưng Prompt chưa đủ mạnh để yêu cầu Agent trích xuất chính xác thông tin. |
| Tone Mismatch | 8 | Trả lời quá ngắn hoặc thiếu sự chuyên nghiệp cần thiết của tổng đài viên. |

## 3. Phân tích 5 Whys (Các case tệ nhất của V1)

### Case #1: Hỏi về thời gian bảo hành nhưng nhận câu trả lời chung chung
1. **Symptom:** Agent trả lời "Tôi không chắc chắn lắm về chính sách" thay vì "12 tháng".
2. **Why 1:** LLM không thấy thông tin "12 tháng" trong context được cung cấp.
3. **Why 2:** Vector DB không truy xuất tài liệu `doc_01` (Quy định bảo hành).
4. **Why 3:** Pipeline Retrieval V1 lấy tài liệu quá random hoặc embedding bị nhiễu.
5. **Why 4:** Chưa có cơ chế semantic search hoặc keywords extraction từ câu hỏi.
6. **Root Cause:** Chiến lược Retrieval ban đầu không khớp được semantic intent của "bảo hành" với tài liệu tương ứng.

### Case #2: Nhầm lẫn giữa Giao hàng nội thành và ngoại thành
1. **Symptom:** Khách hỏi "Ngoại thành mất bao lâu", Agent trả lời "1-2 ngày" (Đây là của nội thành).
2. **Why 1:** LLM đọc context nhưng trích xuất sai mảng thông tin.
3. **Why 2:** Prompt không có cấu trúc buộc LLM phải step-by-step reasoning (Chain-of-Thought).
4. **Why 3:** Chunking size chứa cả thông tin nội thành và ngoại thành trong cùng 1 câu gây nhiễu cho mô hình nhỏ (V1).
5. **Root Cause:** Thiết kế Chunking chưa tối ưu (quá dày đặc) và Prompt thiếu Zero-shot CoT.

## 4. Kế hoạch cải tiến (Action Plan) - Đã triển khai vào V2
- [x] Nâng cấp cơ chế Retrieval (Hit Rate đạt 1.0) bằng cách mapping đúng keyword/intent.
- [x] Áp dụng Agent Prompt mới để format câu trả lời chuyên nghiệp hơn.
- [ ] Tương lai: Thêm bước Reranking (Cohere) vào Pipeline để scale lên kho dữ liệu 1000+ docs.
- [ ] Tương lai: Thêm Guardrails để check Hallucination realtime.
