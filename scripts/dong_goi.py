"""Đóng gói dự án thành một tệp .zip để GỬI CHO BẠN CÙNG NHÓM (người nhận chỉ cần Docker).

Chạy:  python scripts/dong_goi.py          ->  chatbot-caothang-gui.zip (cạnh thư mục dự án)

KHÔNG đưa vào gói: .env (khóa Gemini, mật khẩu), .venv, __pycache__, data/app.db (lịch sử chat và tài khoản của bạn),
tệp báo cáo Word/PDF cá nhân. Người nhận tạo .env riêng từ .env.example."""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent / "chatbot-caothang-gui.zip"

BAO_GOM = ["server.py", "requirements.txt", "constraints-docker.txt", "Dockerfile", "docker-compose.yml", ".dockerignore",
           ".env.example", "scripts", "static", "data", "src", "docs"]
LOAI_TRU_TEN = {".env", "app.db", "nhat_ky_cau_hoi.csv", "lich.moi"}
LOAI_TRU_THU_MUC = {".venv", "__pycache__", "uploads", ".git"}
LOAI_TRU_DUOI = {".pyc", ".docx"}                 # docx: báo cáo cá nhân; bản Word của tài liệu thiết kế vẫn có thể gửi riêng


def hop_le(p: Path) -> bool:
    if p.name in LOAI_TRU_TEN or p.suffix in LOAI_TRU_DUOI:
        return False
    return not any(x in LOAI_TRU_THU_MUC for x in p.relative_to(ROOT).parts)


def main():
    thieu = [m for m in BAO_GOM if not (ROOT / m).exists()]
    if thieu:
        raise SystemExit("Thiếu: " + ", ".join(thieu))
    n = 0
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for muc in BAO_GOM:
            goc = ROOT / muc
            for p in ([goc] if goc.is_file() else sorted(goc.rglob("*"))):
                if p.is_file() and hop_le(p):
                    z.write(p, Path("chatbot-caothang") / p.relative_to(ROOT))
                    n += 1
    # kiểm tra an toàn: tuyệt đối không có .env trong gói
    with zipfile.ZipFile(OUT) as z:
        xau = [t for t in z.namelist() if t.endswith("/.env") or t.endswith("app.db")]
        if xau:
            OUT.unlink()
            raise SystemExit("LỖI: gói chứa tệp nhạy cảm " + str(xau))
    print(f"Đã tạo {OUT}  ({n} tệp, {OUT.stat().st_size / 1e6:.1f} MB)")
    print("Gửi tệp này cho bạn cùng nhóm. Họ giải nén rồi làm theo docs/HuongDan_Docker.md")


if __name__ == "__main__":
    sys.exit(main())
