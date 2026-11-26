"""Đo tốc độ trả lời: so sánh các model Gemini và mức "suy nghĩ" (thinking) trên cùng một bộ câu hỏi.

Chạy:  python scripts/do_toc_do.py
Kết quả in ra bảng: TTFT (thời gian đến chữ đầu tiên), tổng thời gian, công cụ đã gọi.
Dùng số liệu này để chọn GEMINI_MODEL / GEMINI_THINKING_LEVEL trong scripts/config.py và để điền vào báo cáo.
"""
import tempfile
import time
from pathlib import Path

import buoc6_hoi_dap as rag
import chatbot
from config import GEMINI_FALLBACK_MODELS, GEMINI_MODEL

chatbot.APP_DB = Path(tempfile.mkdtemp()) / "app.db"     # ghi nhật ký tạm, không làm bẩn dữ liệu thật

CAU_HOI = ["lịch học hôm nay của cđ cntt 24ai", "sinh viên nộp học phí bằng cách nào"]
MODELS = [GEMINI_MODEL, *GEMINI_FALLBACK_MODELS]
THINKING = [None, "LOW", "MINIMAL"]          # None = mặc định của model


def do_mot_lan(model, thinking, cau_hoi):
    chatbot.GEMINI_MODEL, chatbot.GEMINI_THINKING_LEVEL, chatbot.GEMINI_FALLBACK_MODELS = model, thinking, []
    cid = chatbot.tao_hoi_thoai("do_toc_do")
    phien = chatbot.PhienChat(cid, "do_toc_do")
    t0 = time.time()
    text = "".join(phien.hoi(cau_hoi))
    tong = time.time() - t0
    loi = "quá tải" in text or "đã có lỗi" in text
    return phien.last_ttft, tong, phien.dung[:], loi


def main():
    print("Nạp model embedding và đo bước tìm kiếm trong ChromaDB...")
    rag._khoi_tao()
    t0 = time.time()
    rag.tim_doan("sinh viên nộp học phí bằng cách nào")
    print(f"  Tìm kiếm (embedding + ChromaDB): {time.time() - t0:.2f}s\n")

    print(f"{'model':<26}{'thinking':<10}{'câu hỏi':<40}{'TTFT':>7}{'tổng':>7}  công cụ")
    for model in MODELS:
        for th in THINKING:
            for q in CAU_HOI:
                try:
                    ttft, tong, dung, loi = do_mot_lan(model, th, q)
                    ghi = f"{ttft:>6.1f}s{tong:>6.1f}s  {','.join(dung) or '-'}" + ("  (LỖI)" if loi else "")
                except Exception as e:                       # vd. model không hỗ trợ mức thinking này
                    ghi = f"  lỗi: {str(e)[:60]}"
                print(f"{model:<26}{str(th):<10}{q[:38]:<40}{ghi}")


if __name__ == "__main__":
    main()
