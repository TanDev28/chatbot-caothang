"""Xuất nhật ký câu hỏi thật của người dùng ra CSV để (1) xem lại, (2) gắn nhãn ý định rồi thêm vào data/intent/train.csv,
(3) làm bộ kiểm thử từ câu hỏi thật.   Chạy:  python scripts/xuat_nhat_ky.py   ->  data/nhat_ky_cau_hoi.csv

Cột: id, thoi_gian, cau_hoi, cong_cu_da_goi, danh_gia (1 thích, -1 không thích, rỗng nếu chưa đánh giá), y_dinh_doan, xac_suat, nhan_dung (để trống, bạn điền tay).
Không xuất mã ẩn danh của người dùng (chỉ giữ nội dung câu hỏi) để bảo vệ riêng tư."""
import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import intent                                    # noqa: E402

con = sqlite3.connect(ROOT / "data" / "app.db")
con.row_factory = sqlite3.Row
rows = con.execute("""SELECT c.id, c.ts, c.cau_hoi, c.cong_cu, f.rating
                      FROM chat_log c LEFT JOIN feedback f ON f.log_id = c.id
                      WHERE c.model NOT IN ('-', 'loi', 'rong') OR c.model IS NULL ORDER BY c.id""").fetchall()
out = ROOT / "data" / "nhat_ky_cau_hoi.csv"
with open(out, "w", encoding="utf-8-sig", newline="") as f:          # utf-8-sig để Excel mở đúng tiếng Việt
    w = csv.writer(f)
    w.writerow(["id", "thoi_gian", "cau_hoi", "cong_cu_da_goi", "danh_gia", "y_dinh_doan", "xac_suat", "nhan_dung"])
    for r in rows:
        d = intent.du_doan(r["cau_hoi"])
        w.writerow([r["id"], r["ts"], r["cau_hoi"], r["cong_cu"], r["rating"] if r["rating"] is not None else "",
                    d[0] if d else "", f"{d[1]:.2f}" if d else "", ""])
print(f"Đã xuất {len(rows)} câu hỏi -> {out}")
print("Gắn nhãn đúng vào cột nhan_dung, rồi thêm các dòng đó vào data/intent/train.csv (cột text, label) và bấm 'Huấn luyện lại' ở trang admin.")
