import json
import asyncio
import os
import random
from typing import List, Dict

# Giả lập dữ liệu văn bản (Context Data)
KNOWLEDGE_BASE = [
    {"doc_id": "doc_01", "content": "Quy định bảo hành: Sản phẩm điện tử được bảo hành 12 tháng kể từ ngày mua."},
    {"doc_id": "doc_02", "content": "Chính sách đổi trả: Khách hàng có thể đổi trả hàng trong vòng 7 ngày nếu lỗi từ nhà sản xuất."},
    {"doc_id": "doc_03", "content": "Thời gian giao hàng: Giao hàng nội thành mất 1-2 ngày, ngoại thành mất 3-5 ngày."},
    {"doc_id": "doc_04", "content": "Thanh toán: Chấp nhận thanh toán bằng thẻ tín dụng, chuyển khoản ngân hàng hoặc COD."},
    {"doc_id": "doc_05", "content": "Giờ làm việc: Tổng đài hỗ trợ hoạt động từ 8h sáng đến 10h tối mỗi ngày."},
]

async def generate_qa_from_text(num_pairs: int = 50) -> List[Dict]:
    """
    Sử dụng (hoặc giả lập) LLM API để tạo các cặp (Question, Expected Answer, Context).
    Sinh tự động 50 test cases (kết hợp các mẫu có sẵn) để đảm bảo đủ dữ liệu cho Benchmark.
    """
    print(f"Generating {num_pairs} QA pairs...")
    
    base_templates = [
        ("Bao lâu thì sản phẩm hết hạn bảo hành?", "Sản phẩm điện tử được bảo hành 12 tháng.", "doc_01"),
        ("Tôi có thể đổi trả sản phẩm trong bao lâu?", "Khách hàng có thể đổi trả hàng trong vòng 7 ngày.", "doc_02"),
        ("Giao hàng ra ngoại thành mất bao nhiêu ngày?", "Ngoại thành mất 3-5 ngày.", "doc_03"),
        ("Shop có nhận ship COD không?", "Có, chấp nhận thanh toán COD.", "doc_04"),
        ("Tổng đài làm việc đến mấy giờ?", "Tổng đài làm việc đến 10h tối.", "doc_05"),
        ("Tại sao tôi không được đổi trả sau 10 ngày mua?", "Chính sách chỉ hỗ trợ đổi trả trong vòng 7 ngày.", "doc_02"), # Adversarial
    ]

    dataset = []
    for i in range(num_pairs):
        template = base_templates[i % len(base_templates)]
        doc = next(d for d in KNOWLEDGE_BASE if d["doc_id"] == template[2])
        
        # Thêm một chút biến thể cho câu hỏi
        question = template[0] if i < len(base_templates) else f"{template[0]} (Biến thể {i})"
        
        dataset.append({
            "question": question,
            "expected_answer": template[1],
            "context": doc["content"],
            "expected_retrieval_ids": [template[2]],  # ID tài liệu cần lấy được
            "metadata": {"difficulty": "hard" if i % 6 == 5 else "normal", "test_id": f"tc_{i:03d}"}
        })
        
    return dataset

async def main():
    os.makedirs("data", exist_ok=True)
    qa_pairs = await generate_qa_from_text(50)
    
    with open("data/golden_set.jsonl", "w", encoding="utf-8") as f:
        for pair in qa_pairs:
            f.write(json.dumps(pair, ensure_ascii=False) + "\n")
    print("Done! Saved 50 test cases to data/golden_set.jsonl")

if __name__ == "__main__":
    asyncio.run(main())
