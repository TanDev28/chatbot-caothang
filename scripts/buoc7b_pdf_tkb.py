"""BƯỚC 7b: Đọc các thời khóa biểu dạng PDF.

1) doc_tkb_pdf_lop(): K26.HK2.2627.pdf - thời khóa biểu theo LỚP (giống file Excel nhưng ở dạng PDF).
   Mỗi trang có 4 lớp (4 cột), 7 ngày x 6 tiết. Ta dựng lại bảng bằng TỌA ĐỘ từng từ.
   -> trả về các dòng cùng định dạng với bảng `tkb` (lop, hk, buoi, gvcn, thu, tiet_bd, tiet_kt, mon, gv).

2) doc_tkb_chung(): các môn học CHUNG của nhiều lớp (Giáo dục chính trị 1, 2, Pháp luật).
   Mỗi dòng PDF = 1 môn học, áp dụng cho 1-3 lớp, lịch viết dạng chữ "Tuần 27,31,33 tiết 7-11".
   -> trả về các dòng của bảng `tkb_chung`: mỗi dòng = (lớp, hình thức, thứ, danh sách tuần, tiết).
"""
import re
from datetime import date

import pymupdf

# ------------------------------------------------------------------ 1. TKB K26 (theo lớp)
LE_COT = [70, 205, 334, 462, 600]      # ranh giới x của 4 cột lớp (đo từ file thực tế)


def _cot_cua(x):
    for i in range(4):
        if LE_COT[i] <= x < LE_COT[i + 1]:
            return i
    return None


def doc_tkb_pdf_lop(path, hk: int) -> list[dict]:
    kq = []
    for trang in pymupdf.open(path):
        tu = [((x0 + x1) / 2, (y0 + y1) / 2, x0, t) for x0, y0, x1, y1, t, *_ in trang.get_text("words")]
        # --- tiêu đề: tên lớp (y~56), buổi (y~72), GVCN (y~88)
        def dong(y_min, y_max):
            cot = {i: [] for i in range(4)}
            for cx, cy, x0, t in sorted(tu, key=lambda w: (w[0])):
                if y_min <= cy <= y_max and x0 > 70 and _cot_cua(x0) is not None:
                    cot[_cot_cua(x0)].append(t)
            return {i: " ".join(v).strip() for i, v in cot.items()}
        lop, buoi, gvcn = dong(50, 66), dong(66, 82), dong(82, 98)
        # --- nhãn tiết (1..6) ở x ~55 -> xác định các hàng; hàng thứ i thuộc ngày i//6, tiết i%6+1
        nhan = sorted((cy, int(t)) for cx, cy, x0, t in tu if t.isdigit() and 1 <= int(t) <= 6 and 48 < x0 < 64 and cy > 105)
        if len(nhan) < 42:
            continue                                                  # trang không phải bảng thời khóa biểu
        nhan = nhan[:42]
        bien = [(nhan[i][0] + nhan[i + 1][0]) / 2 for i in range(41)]
        def hang_cua(cy):
            return sum(1 for b in bien if cy > b)
        for c in range(4):
            ten = lop[c]
            if not ten.startswith("CĐ"):
                continue
            o = {}                                                    # (ngày, tiết) -> các từ
            for cx, cy, x0, t in tu:
                if cy > 105 and x0 > 70 and _cot_cua(x0) == c and not (48 < x0 < 64 and t.isdigit()):
                    h = hang_cua(cy)
                    o.setdefault(h, []).append((cy, x0, t))
            for ngay in range(7):
                truoc, bd = None, 1
                for t in range(7):
                    v = None
                    if t < 6 and (ngay * 6 + t) in o:
                        v = " ".join(w for _, _, w in sorted(o[ngay * 6 + t])).strip() or None
                    if v != truoc:
                        if truoc:
                            tach = re.match(r"^(.*?)\s*\((.*)\)\s*$", truoc)
                            kq.append({"lop": ten, "hk": hk, "buoi": buoi[c] or None, "gvcn": gvcn[c] or None,
                                       "thu": ngay + 2, "tiet_bd": bd, "tiet_kt": t,
                                       "mon": tach.group(1) if tach else truoc, "gv": tach.group(2) if tach else None})
                        bd, truoc = t + 1, v
    return kq


# ------------------------------------------------------------------ 2. MÔN CHUNG (GDCT, Pháp luật)
def _thu(s: str):
    s = (s or "").lower()
    if "chủ" in s:
        return 8
    m = re.search(r"\d", s)
    return int(m.group()) if m else None


def _doan_lich(text: str):
    """'Tuần 30,31,32 tiết 8-12; Tuần 33 tiết 7-12' -> [([30,31,32], 8, 12), ([33], 7, 12)]"""
    kq = []
    for m in re.finditer(r"Tu[ầâ]n\s*:?\s*([\d\s,]+?)\s*ti[ếe]t(?:\s*học)?\s*(\d+)\s*-\s*(\d+)", text.replace("\n", " ")):
        tuan = [int(x) for x in re.findall(r"\d+", m.group(1))]
        kq.append((tuan, int(m.group(2)), int(m.group(3))))
    return kq


def _ngay(text: str):
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", (text or "").replace("\n", ""))
    if not m:
        return None
    n = int(m.group(3))
    try:
        return date(n + 2000 if n < 100 else n, int(m.group(2)), int(m.group(1))).isoformat()
    except ValueError:
        return None                                                  # ngày gõ sai trong file gốc


def _cac_lop(text: str) -> list[str]:
    ds = []
    for dong in (text or "").split("\n"):
        dong = dong.strip()
        if dong.startswith("CĐ") or not ds:
            ds.append(dong)
        else:
            ds[-1] += " " + dong                                     # tên lớp bị xuống dòng
    return [re.sub(r"\s+", " ", d).strip() for d in ds if d.strip()]


def doc_tkb_chung(path, hk: int) -> list[dict]:
    kq = []
    for trang in pymupdf.open(path):
        for bang in trang.find_tables().tables:
            if len(bang.rows) < 3:
                continue

            def o(hang, i):
                if i >= len(hang.cells) or hang.cells[i] is None:
                    return ""
                return trang.get_text("text", clip=pymupdf.Rect(hang.cells[i])).strip()

            tieu_de = " ".join(o(bang.rows[0], i) for i in range(len(bang.rows[0].cells)))
            lech = 1 if "Buổi" in tieu_de or "Buoi" in tieu_de else 0      # file HK1 có thêm cột "Buổi"
            for hang in bang.rows[2:]:
                if not o(hang, 0).strip().isdigit():
                    continue
                lop_ds = _cac_lop(o(hang, 1))
                mon, gv = re.sub(r"\s+", " ", o(hang, 3)), re.sub(r"\s+", " ", o(hang, 4))
                buoi = o(hang, 5).strip() if lech else None
                phong = re.sub(r"\s+", "", o(hang, 5 + lech))
                tu_ngay, den_ngay = _ngay(o(hang, 10 + lech)), _ngay(o(hang, 11 + lech))
                ghi_chu = re.sub(r"\s+", " ", o(hang, 12 + lech)) or None
                for hinh_thuc, i_thu, i_lich in (("trực tiếp", 6 + lech, 7 + lech), ("trực tuyến", 8 + lech, 9 + lech)):
                    thu = _thu(o(hang, i_thu))
                    for tuan, t1, t2 in _doan_lich(o(hang, i_lich)):
                        if thu is None:
                            continue
                        for lop in lop_ds:
                            kq.append({"lop": lop, "hk": hk, "mon": mon, "gv": gv, "buoi": buoi,
                                       "phong": phong if hinh_thuc == "trực tiếp" else None,
                                       "hinh_thuc": hinh_thuc, "thu": thu,
                                       "tuan": ",".join(map(str, tuan)), "tiet_bd": t1, "tiet_kt": t2,
                                       "tu_ngay": tu_ngay, "den_ngay": den_ngay, "ghi_chu": ghi_chu})
    return kq


if __name__ == "__main__":
    import sys
    from pathlib import Path
    src = Path(__file__).resolve().parent.parent / "src"
    a = doc_tkb_pdf_lop(src / "K26.HK2.2627.pdf", 2)
    print("K26 HK2:", len(a), "dòng;", len({x['lop'] for x in a}), "lớp")
    for x in a[:6]:
        print(" ", x)
    b = doc_tkb_chung(src / "TKB GDCT1, GDCT2, PL (HK2.2627) - 061126.pdf", 2)
    c = doc_tkb_chung(src / "TKB HK1 Năm học 2627, Các môn học Giáo dục chính trị 1, Giáo dục chính trụ 2, Pháp luật.pdf", 1)
    print("GDCT HK2:", len(b), "HK1:", len(c))
    for x in b[:4] + c[:4]:
        print(" ", x)
