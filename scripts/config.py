"""Cấu hình dùng chung cho các script (đổi 1 chỗ, mọi script đều đổi theo)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHUNKS_FILE = ROOT / "data" / "so_tay" / "chunks.json"
CHROMA_DIR = ROOT / "data" / "chroma"          # nơi ChromaDB lưu dữ liệu trên ổ đĩa
COLLECTION = "so_tay_sinh_vien"                # tên "bảng" trong ChromaDB

# Model embedding. Muốn nhẹ/nhanh hơn thì đổi thành "intfloat/multilingual-e5-small"
# (nhớ chạy lại buoc5_tao_index.py sau khi đổi, vì vector của 2 model không dùng lẫn được).
EMBED_MODEL = "BAAI/bge-m3"

# --- Bước 6: LLM -------------------------------------------------------------
GEMINI_MODEL = "gemini-3.1-flash-lite"   # tên model đổi theo thời gian; nếu báo lỗi 404, chạy scripts/buoc6_kiem_tra_gemini.py để xem tên đang dùng được
GEMINI_FALLBACK_MODELS = ["gemini-3.5-flash", "gemini-3.7-flash", "gemini-3.8-flash"]   # thử lần lượt khi model chính quá tải (tên lấy từ buoc6_kiem_tra_gemini.py)
TOP_K = 5                        # số đoạn đưa cho LLM đọc
MAX_DISTANCE = 0.50                 # đoạn có distance lớn hơn mức này coi như không liên quan (đo lại bằng danh_gia_truy_xuat.py)
MIN_TFIDF = 0.20                    # câu hỏi KHÔNG DẤU: chỉ nhận đoạn có độ tương đồng TF-IDF từ mức này trở lên
GEMINI_THINKING_LEVEL = None          # None = mặc định của model. Thử "LOW" hoặc "MINIMAL" để trả lời nhanh hơn (xem scripts/do_toc_do.py)

# Mức "suy nghĩ" theo từng model. Đo thực tế: gemini-3.1-flash-lite để mặc định mất ~50s, MINIMAL chỉ ~2.5s.
# Model nào không hỗ trợ mức này (lỗi 400) thì chatbot tự bỏ cấu hình và thử lại.
THINKING_THEO_MODEL = {
    "gemini-3.1-flash-lite": "MINIMAL",
    "gemini-3.5-flash": "MINIMAL",
    "gemini-3.7-flash": "LOW",
    "gemini-3.8-flash": "LOW",
}
