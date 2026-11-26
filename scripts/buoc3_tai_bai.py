"""BƯỚC 3: Tải từng bài trong links.json, lấy văn bản (HTML hoặc PDF đính kèm).

Chạy:  python scripts/buoc3_tai_bai.py
Kết quả:
  data/so_tay/pdf/*.pdf      : các file PDF đính kèm tải về
  data/so_tay/text/*.json    : mỗi bài 1 file {title, url, date, text, ...}
  data/so_tay/bao_cao.txt    : bài nào ít chữ / PDF là ảnh -> cần xử lý tay
"""
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import pymupdf                      # đọc PDF (pip install pymupdf)
import requests
from bs4 import BeautifulSoup

BASE = "https://ctct.caothang.edu.vn"
ROOT = Path(__file__).resolve().parent.parent / "data" / "so_tay"
PDF_DIR, TEXT_DIR = ROOT / "pdf", ROOT / "text"
MIN_CHARS = 200                     # ít hơn số này coi như "gần như rỗng"


def slug_tu_url(url: str) -> str:
    """'https://.../xu-ly-su-co-chay.html' -> 'xu-ly-su-co-chay' (dùng đặt tên file)."""
    return Path(urlparse(url).path).stem


def tai_trang(url: str) -> BeautifulSoup:
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    resp.encoding = "utf-8"
    return BeautifulSoup(resp.text, "html.parser")


def html_thanh_chu(noi_dung) -> str:
    """Chuyển phần <div class='article-content'> thành chữ thường.
    Bảng (<table>) được đổi thành các dòng 'ô1 | ô2 | ô3' để không mất cấu trúc."""
    for bang in noi_dung.find_all("table"):
        dong = []
        for tr in bang.find_all("tr"):
            o = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            dong.append(" | ".join(o))
        bang.replace_with("\n" + "\n".join(dong) + "\n")

    text = noi_dung.get_text("\n")              # mỗi thẻ -> xuống dòng
    text = text.replace("\xa0", " ")            # &nbsp;
    text = re.sub(r"[ \t]+", " ", text)         # gộp khoảng trắng
    text = re.sub(r"\n\s*\n+", "\n\n", text)    # gộp dòng trống thừa
    return text.strip()


def pdf_thanh_chu(duong_dan: Path) -> str:
    """Trích chữ từ PDF. PDF dạng ảnh scan sẽ trả về chuỗi rỗng (cần OCR)."""
    with pymupdf.open(duong_dan) as doc:
        return "\n\n".join(trang.get_text() for trang in doc).strip()


def xu_ly_bai(bai: dict) -> dict:
    soup = tai_trang(bai["url"])
    noi_dung = soup.select_one("article.article-detail div.article-content")
    if noi_dung is None:
        raise ValueError("Không tìm thấy div.article-content")

    # 1) Có file đính kèm không? (link /uploads/... kết thúc .pdf)
    pdf_links = [urljoin(BASE, a["href"]) for a in noi_dung.find_all("a", href=True)
                 if a["href"].lower().endswith(".pdf")]
    # Link đính kèm khác loại (doc, xlsx, ảnh) -> chỉ ghi nhận để xử lý tay
    khac = [a["href"] for a in noi_dung.find_all("a", href=True)
            if "/uploads/" in a["href"] and not a["href"].lower().endswith(".pdf")]
    anh = [i["src"] for i in noi_dung.find_all("img", src=True)]

    # 2) Chữ từ HTML
    phan_text = [html_thanh_chu(noi_dung)]

    # 3) Tải PDF và lấy chữ
    pdf_files = []
    for link in pdf_links:
        ten = Path(urlparse(link).path).name
        dich = PDF_DIR / ten
        if not dich.exists():
            r = requests.get(link, timeout=60)
            r.raise_for_status()
            dich.write_bytes(r.content)
        pdf_files.append(ten)
        phan_text.append(pdf_thanh_chu(dich))

    text = "\n\n".join(p for p in phan_text if p)
    return {
        "title": bai["title"], "url": bai["url"], "date": bai["date"],
        "pdf_files": pdf_files, "other_attachments": khac, "images": anh,
        "n_chars": len(text), "text": text,
    }


def main():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    links = json.loads((ROOT / "links.json").read_text(encoding="utf-8"))

    canh_bao = []
    for i, bai in enumerate(links, 1):
        slug = slug_tu_url(bai["url"])
        try:
            kq = xu_ly_bai(bai)
        except Exception as e:                       # 1 bài lỗi không làm sập cả chương trình
            print(f"[{i}/{len(links)}] LỖI {slug}: {e}")
            canh_bao.append(f"LỖI  {slug}: {e}")
            continue

        (TEXT_DIR / f"{slug}.json").write_text(
            json.dumps(kq, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[{i}/{len(links)}] {kq['n_chars']:>6} ký tự | pdf={len(kq['pdf_files'])} | {slug}")

        if kq["n_chars"] < MIN_CHARS or kq["images"] or kq["other_attachments"]:
            canh_bao.append(
                f"{slug}: {kq['n_chars']} ký tự, ảnh={len(kq['images'])}, "
                f"file khác={kq['other_attachments']}")
        time.sleep(0.5)                              # nghỉ nửa giây để không làm nặng web trường

    (ROOT / "bao_cao.txt").write_text("\n".join(canh_bao), encoding="utf-8")
    print(f"\nXong. {len(canh_bao)} bài cần kiểm tra -> {ROOT / 'bao_cao.txt'}")


if __name__ == "__main__":
    main()
