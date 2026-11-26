"""BƯỚC 8c: Admin upload tài liệu PDF mới -> làm sạch -> cắt chunk -> embedding -> lưu ChromaDB.

Dùng lại đúng các hàm của Bước 4 và Bước 5, chỉ ghép thành một quy trình cho file mới.
"""
import re
from pathlib import Path

import pymupdf

import buoc6_hoi_dap as rag                      # dùng lại model embedding + ChromaDB đã nạp
from buoc4_chunk import gom_chunk, lam_sach, tach_muc
from config import ROOT

UPLOAD_DIR = ROOT / "data" / "uploads"
MIN_KY_TU_MOI_TRANG = 80                          # ít hơn mức này/trang => nghi PDF là ảnh scan


class PdfAnhError(Exception):
    """PDF không có lớp chữ (scan). Cần file text chuẩn hoặc chạy OCR."""


# ---------------------------------------------------------------- OCR cho PDF dạng ảnh (scan)
TOI_DA_TRANG_OCR = 30                             # giới hạn để không tốn quá nhiều lượt gọi / thời gian
PROMPT_OCR = ("Chép lại CHÍNH XÁC toàn bộ chữ tiếng Việt trong ảnh trang tài liệu này, giữ nguyên dấu, số liệu, thứ tự và xuống dòng. "
              "Không tóm tắt, không giải thích, không thêm lời dẫn. Nếu trang không có chữ thì trả về chuỗi rỗng.")


def _ocr_tesseract(png: bytes) -> str | None:
    """OCR cục bộ bằng Tesseract nếu máy có cài (cần gói ngôn ngữ 'vie'). Không có thì trả None để dùng phương án khác."""
    import shutil
    import subprocess
    import tempfile
    exe = shutil.which("tesseract")
    if not exe:
        return None
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "trang.png"
        f.write_bytes(png)
        r = subprocess.run([exe, str(f), "stdout", "-l", "vie"], capture_output=True, text=True, timeout=120)
        return r.stdout if r.returncode == 0 else None


def _ocr_gemini(png: bytes) -> str:
    import os
    from google import genai
    from google.genai import types
    from config import GEMINI_MODEL
    cl = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=types.HttpOptions(timeout=60000))
    r = cl.models.generate_content(model=GEMINI_MODEL, contents=[types.Part.from_bytes(data=png, mime_type="image/png"), PROMPT_OCR],
                                   config=types.GenerateContentConfig(temperature=0.0))
    return (r.text or "").strip()


def ocr_pdf(du_lieu: bytes) -> tuple[str, str]:
    """-> (văn bản, phương pháp). Thử Tesseract cục bộ trước, không có thì dùng Gemini nhìn ảnh từng trang."""
    cac_trang, phuong_phap = [], "Tesseract (cục bộ)"
    with pymupdf.open(stream=du_lieu, filetype="pdf") as doc:
        if doc.page_count > TOI_DA_TRANG_OCR:
            raise ValueError(f"PDF có {doc.page_count} trang, OCR tối đa {TOI_DA_TRANG_OCR} trang mỗi lần. Hãy tách file nhỏ hơn.")
        for trang in doc:
            png = trang.get_pixmap(dpi=150).tobytes("png")
            t = _ocr_tesseract(png)
            if t is None:
                phuong_phap, t = "Gemini (đọc ảnh từng trang)", _ocr_gemini(png)
            cac_trang.append(t)
    return "\n".join(cac_trang), phuong_phap


def them_pdf(du_lieu: bytes, ten_file: str, tieu_de: str, ocr: bool = False) -> dict:
    # 1) Đọc chữ từ PDF
    with pymupdf.open(stream=du_lieu, filetype="pdf") as doc:
        so_trang = doc.page_count
        text = "\n".join(trang.get_text() for trang in doc)

    # 2) Luồng ngoại lệ trong đặc tả: PDF ảnh -> báo lỗi rõ ràng, hoặc chạy OCR nếu quản trị viên đồng ý
    phuong_phap_ocr = None
    if len(text.strip()) < MIN_KY_TU_MOI_TRANG * max(so_trang, 1):
        if not ocr:
            raise PdfAnhError("File PDF có vẻ là dạng ảnh (scan), không đọc được chữ. "
                              "Vui lòng upload file PDF/Text chuẩn, hoặc tích chọn 'Cho phép OCR' rồi tải lại để hệ thống nhận dạng chữ.")
        text, phuong_phap_ocr = ocr_pdf(du_lieu)
        if len(text.strip()) < MIN_KY_TU_MOI_TRANG * max(so_trang, 1):
            raise PdfAnhError("OCR không nhận dạng được đủ chữ từ file này (ảnh mờ hoặc không có chữ). Hãy dùng bản scan rõ hơn.")

    # 3) Làm sạch + cắt chunk (cùng quy tắc Bước 4)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (UPLOAD_DIR / Path(ten_file).name).write_bytes(du_lieu)            # lưu bản gốc
    slug = re.sub(r"\W+", "-", Path(ten_file).stem.lower()).strip("-")
    chunks = []
    for so_muc, (tieu_de_muc, cac_doan) in enumerate(tach_muc(lam_sach(text), tieu_de)):
        for so_chunk, nd in enumerate(gom_chunk(cac_doan)):
            chunks.append({"id": f"upload-{slug}__{so_muc:02d}_{so_chunk:02d}", "heading": tieu_de_muc, "text": nd,
                           "embedding_text": nd if tieu_de_muc == tieu_de else f"{tieu_de} › {tieu_de_muc}\n{nd}"})

    # 4) Embedding + lưu vào ChromaDB
    kq = them_chunks(tieu_de, chunks, url=f"upload://{ten_file}")
    return {"so_trang": so_trang, "da_ocr": phuong_phap_ocr is not None, "phuong_phap_ocr": phuong_phap_ocr, **kq}


def them_chunks(tieu_de: str, chunks: list[dict], url: str = "") -> dict:
    """Bước chung cho MỌI nguồn dữ liệu (PDF, văn bản, trang web, chương trình đào tạo...): embedding + lưu ChromaDB.
    Mỗi chunk: {id, heading, text, embedding_text, url (tùy chọn)}. Nạp lại cùng tiêu đề sẽ thay thế bản cũ."""
    if not chunks:
        raise ValueError("Không có nội dung nào để thêm.")
    rag._khoi_tao()
    rag._col.delete(where={"doc_title": tieu_de})                   # xóa bản cũ cùng tiêu đề để không bị trùng
    vec = rag._embedder.encode([c["embedding_text"] for c in chunks], batch_size=16, normalize_embeddings=True)
    rag._col.add(ids=[c["id"] for c in chunks], embeddings=vec.tolist(),
                 documents=[c["text"] for c in chunks],
                 metadatas=[{"doc_title": tieu_de, "heading": c["heading"], "url": c.get("url") or url} for c in chunks])
    return {"so_chunk": len(chunks), "tong_chunk_trong_db": rag._col.count()}


# ---------------------------------------------------------------- Văn bản dán trực tiếp và trang web
def _cat_van_ban(text: str, tieu_de: str, tien_to_id: str) -> list[dict]:
    chunks = []
    for so_muc, (tieu_de_muc, cac_doan) in enumerate(tach_muc(lam_sach(text), tieu_de)):
        for so_chunk, nd in enumerate(gom_chunk(cac_doan)):
            chunks.append({"id": f"{tien_to_id}__{so_muc:02d}_{so_chunk:02d}", "heading": tieu_de_muc, "text": nd,
                           "embedding_text": nd if tieu_de_muc == tieu_de else f"{tieu_de} › {tieu_de_muc}\n{nd}"})
    return chunks


def them_van_ban(tieu_de: str, text: str, url: str = "") -> dict:
    """Admin dán văn bản (thông báo, hỏi đáp, quy định mới...) -> thêm vào cơ sở tri thức."""
    text = (text or "").strip()
    if len(text) < 40:
        raise ValueError("Nội dung quá ngắn (cần ít nhất 40 ký tự).")
    slug = re.sub(r"\W+", "-", tieu_de.lower()).strip("-")[:60] or "van-ban"
    chunks = _cat_van_ban(text, tieu_de, f"text-{slug}")
    return them_chunks(tieu_de, chunks, url=url or "text://nhap-tay")


def _url_an_toan(url: str):
    """Chặn tải về các địa chỉ nội bộ (SSRF): chỉ http/https và chỉ địa chỉ IP công cộng."""
    import ipaddress
    import socket
    from urllib.parse import urlparse
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ValueError("Đường dẫn phải bắt đầu bằng http:// hoặc https://")
    for info in socket.getaddrinfo(u.hostname, None):
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ValueError("Không cho phép tải từ địa chỉ nội bộ.")


def them_url(tieu_de: str, url: str) -> dict:
    """Admin nhập đường dẫn một trang web -> tải, lấy chữ chính, cắt đoạn, thêm vào cơ sở tri thức."""
    import requests
    from bs4 import BeautifulSoup
    _url_an_toan(url)
    r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0 (chatbot-sinh-vien-cao-thang)"}, stream=True)
    r.raise_for_status()
    du_lieu = r.raw.read(3 * 1024 * 1024 + 1, decode_content=True)             # tối đa 3 MB
    if len(du_lieu) > 3 * 1024 * 1024:
        raise ValueError("Trang quá lớn (tối đa 3 MB).")
    s = BeautifulSoup(du_lieu, "html.parser")
    for t in s(["script", "style", "noscript", "nav", "header", "footer", "form"]):
        t.decompose()
    goc = s.find("main") or s.find("article") or s.body or s
    text = "\n".join(x.strip() for x in goc.get_text("\n").splitlines() if x.strip())
    if len(text) < 200:
        raise ValueError("Không lấy được nội dung chữ từ trang này (có thể trang nạp bằng JavaScript).")
    slug = re.sub(r"\W+", "-", tieu_de.lower()).strip("-")[:60] or "trang-web"
    return them_chunks(tieu_de, _cat_van_ban(text, tieu_de, f"web-{slug}"), url=url)
