"""BƯỚC 2: Lấy danh sách các bài trong mục "Sổ tay sinh viên 2025" của trang CTCT.

Chạy:  python scripts/buoc2_lay_link.py
Kết quả: data/so_tay/links.json
"""
import json
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

# --- Cấu hình ---------------------------------------------------------------
BASE = "https://ctct.caothang.edu.vn"
LIST_URL = BASE + "/so-tay-sinh-vien-2025/?trang={}"   # {} sẽ được thay bằng số trang
SO_TRANG = 3                                          # trang đang có 3 trang phân trang
OUT = Path(__file__).resolve().parent.parent / "data" / "so_tay" / "links.json"


def lay_link_mot_trang(so_trang: int) -> list[dict]:
    """Tải 1 trang danh sách, trả về list các {title, url, date}."""
    resp = requests.get(LIST_URL.format(so_trang), timeout=20)
    resp.raise_for_status()                 # nếu lỗi (404, 500...) thì dừng luôn, khỏi chạy tiếp
    resp.encoding = "utf-8"                 # ép đọc đúng tiếng Việt

    soup = BeautifulSoup(resp.text, "html.parser")

    bai_viet = []
    # Mỗi bài nằm trong <div class="card article-card">, tên bài là <h6 class="card-title"><a>
    for the_a in soup.select("div.article-card h6.card-title a"):
        ngay = the_a.find_parent("div", class_="card-body").find("small")
        bai_viet.append({
            "title": the_a.get_text(strip=True),
            "url": urljoin(BASE, the_a["href"]),        # '/abc.html' -> 'https://.../abc.html'
            "date": ngay.get_text(strip=True) if ngay else None,
        })
    return bai_viet


def main():
    tat_ca = []
    for n in range(1, SO_TRANG + 1):
        ds = lay_link_mot_trang(n)
        print(f"Trang {n}: {len(ds)} bài")
        tat_ca.extend(ds)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(tat_ca, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Tổng {len(tat_ca)} bài -> {OUT}")


if __name__ == "__main__":
    main()
