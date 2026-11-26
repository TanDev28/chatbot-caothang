"""BƯỚC 4: Làm sạch văn bản và cắt thành các đoạn (chunk).

Chạy:  python scripts/buoc4_chunk.py
Đọc :  data/so_tay/text/*.json
Ghi  :  data/so_tay/chunks.json
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "data" / "so_tay"
MAX_CHARS = 900          # mỗi chunk dài tối đa ~900 ký tự (khoảng 1 đoạn văn dài)

# Các dòng "mở đầu có cấu trúc": luôn bắt đầu một đoạn mới, không nối vào dòng trước
RE_CAU_TRUC = re.compile(r"^(Chương|Điều|Mục|PHẦN)\b|^\d+[\.\)]\s|^[a-zđ]\)\s|^[-•+–]\s", re.I)
RE_CHUONG = re.compile(r"^Chương\s+[IVXLC\d]+", re.I)
RE_DIEU = re.compile(r"^Điều\s+\d+", re.I)
RE_KET_CAU = re.compile(r"[.:;!?…]$")     # câu kết thúc bằng dấu này


# ---------------------------------------------------------------- 1. LÀM SẠCH
def lam_sach(text: str) -> list[str]:
    """Trả về danh sách 'đoạn' (mỗi phần tử là 1 đoạn văn đã nối dòng)."""
    dong = [d.strip() for d in text.splitlines()]
    dong = [d for d in dong if d and not d.startswith("📎")]    # bỏ dòng trống và dòng '📎 file.pdf'

    doan: list[str] = []
    for d in dong:
        truoc = doan[-1] if doan else None
        # Nối vào dòng trước nếu: dòng trước chưa kết thúc câu, đủ dài (PDF xuống dòng cứng
        # ở cuối dòng ~60-70 ký tự) và dòng này không phải đầu mục mới.
        if truoc and not RE_KET_CAU.search(truoc) and len(truoc) >= 35 and not RE_CAU_TRUC.match(d):
            doan[-1] = truoc + " " + d
        else:
            doan.append(d)
    return [re.sub(r"\s+", " ", x) for x in doan]


# ---------------------------------------------------------------- 2. TÁCH THEO MỤC
def tach_muc(doan: list[str], tieu_de_bai: str) -> list[tuple[str, list[str]]]:
    """Chia các đoạn thành các mục theo 'Chương' / 'Điều'.
    Trả về [(tiêu đề mục, [các đoạn trong mục]), ...]"""
    muc = []                 # kết quả
    chuong, dieu = "", ""
    hien_tai: list[str] = []

    def dong_muc():
        if hien_tai:
            tieu_de = " › ".join(x for x in (chuong, dieu) if x) or tieu_de_bai
            muc.append((tieu_de, hien_tai.copy()))
            hien_tai.clear()

    for d in doan:
        if RE_CHUONG.match(d):
            dong_muc(); chuong, dieu = d, ""
            continue                       # tiêu đề chương không cần nằm trong nội dung
        if RE_DIEU.match(d):
            dong_muc(); dieu = d
            hien_tai.append(d)             # giữ dòng 'Điều N...' ở đầu nội dung
            continue
        hien_tai.append(d)
    dong_muc()
    return muc


# ---------------------------------------------------------------- 3. CẮT THÀNH CHUNK
def gom_chunk(cac_doan: list[str]) -> list[str]:
    """Gom các đoạn liên tiếp thành chunk <= MAX_CHARS. Đoạn quá dài thì cắt tại dấu chấm."""
    chunk, hien_tai = [], ""
    for d in cac_doan:
        # đoạn đơn lẻ dài hơn MAX -> cắt theo câu
        phan = [d] if len(d) <= MAX_CHARS else re.split(r"(?<=[.;])\s+", d)
        for p in phan:
            if hien_tai and len(hien_tai) + len(p) + 1 > MAX_CHARS:
                chunk.append(hien_tai); hien_tai = p
            else:
                hien_tai = (hien_tai + "\n" + p) if hien_tai else p
    if hien_tai:
        chunk.append(hien_tai)
    return chunk


def main():
    tat_ca = []
    for f in sorted((ROOT / "text").glob("*.json")):
        bai = json.loads(f.read_text(encoding="utf-8"))
        slug = f.stem
        doan = lam_sach(bai["text"])
        for so_muc, (tieu_de_muc, cac_doan) in enumerate(tach_muc(doan, bai["title"])):
            for so_chunk, noi_dung in enumerate(gom_chunk(cac_doan)):
                tat_ca.append({
                    "id": f"{slug}__{so_muc:02d}_{so_chunk:02d}",
                    "doc_title": bai["title"],
                    "url": bai["url"],
                    "heading": tieu_de_muc,
                    "text": noi_dung,
                    # Đây là chuỗi sẽ được chuyển thành vector ở Bước 5:
                    # gắn tên tài liệu + mục để chunk "tự mang theo ngữ cảnh"
                    "embedding_text": f"{bai['title']} › {tieu_de_muc}\n{noi_dung}",
                })

    out = ROOT / "chunks.json"
    out.write_text(json.dumps(tat_ca, ensure_ascii=False, indent=2), encoding="utf-8")
    do_dai = [len(c["text"]) for c in tat_ca]
    print(f"{len(tat_ca)} chunk | ngắn nhất {min(do_dai)} | dài nhất {max(do_dai)} | "
          f"trung bình {sum(do_dai)//len(do_dai)} ký tự -> {out}")


if __name__ == "__main__":
    main()
