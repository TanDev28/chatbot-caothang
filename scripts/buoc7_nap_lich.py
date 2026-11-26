"""BƯỚC 7: Đọc các file lịch (Excel, PDF) -> làm phẳng -> nạp vào SQLite.

Chạy:  python scripts/buoc7_nap_lich.py
Đọc :  src/*.xls, src/2627_LPH_HK1*.pdf, src/Lịch thi*.xls
Ghi  :  data/lich.db  với các bảng:
   tkb(lop, hk, buoi, gvcn, thu, tiet_bd, tiet_kt, mon, gv)      thời khóa biểu theo lớp
   phong_hoc(lop, buoi, tuan, ma)                                 phòng lý thuyết theo lớp/tuần/buổi
   tuan(tuan, tu_ngay, den_ngay)                                  tuần học -> ngày
   lich_thi(lop, hoc_phan, thoi_gian, ngay_thi, phong, ghi_chu)   lịch thi
   lich_dao_tao(lop, buoi, ky_hieu, y_nghia, tu_ngay, den_ngay, tuan_dau, tuan_cuoi)
                                                                  kế hoạch cả năm: học, thi, thực tập, dự trữ...
   ky_hieu(khoa, ky_hieu, y_nghia, bo_mon)                        danh mục ký hiệu (TT = Thực tập tốt nghiệp...)
   tkb_chung(lop, hk, mon, gv, buoi, phong, hinh_thuc, thu, tuan, tiet_bd, tiet_kt, tu_ngay, den_ngay, ghi_chu)
                                                                  môn chung (GDCT 1, 2, Pháp luật) của nhiều lớp
   sinh_vien(mssv, ho_ten, lop)                                   sinh viên ẢO để demo
"""
import random
import re
import sqlite3
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pymupdf

from buoc7b_pdf_tkb import doc_tkb_chung, doc_tkb_pdf_lop

from config import ROOT

SRC = ROOT / "src"
DB = ROOT / "data" / "lich.db"
FILE_CAU_HINH = ROOT / "data" / "cau_hinh_lich.json"      # Admin chỉnh được trên giao diện
MAC_DINH = {"nam_hoc": "2026-2027", "tuan_1": "2026-08-24", "het_hk1": "2027-02-14"}


def doc_cau_hinh() -> dict:
    """Năm học, ngày bắt đầu tuần 1 (phải là thứ Hai) và ngày cuối học kỳ 1. Đổi năm học chỉ cần sửa 3 giá trị này."""
    cfg = dict(MAC_DINH)
    try:
        import json
        cfg.update(json.loads(FILE_CAU_HINH.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    return cfg


TUAN_1 = date.fromisoformat(doc_cau_hinh()["tuan_1"])      # thứ Hai của tuần 1

FILES_TKB = [("K24.HK1.2627.xls", 1), ("K25_HK1_2627.xls", 1), ("K26_HK1_2627.xls", 1),
             ("K25.HK2.2627.xls", 2)]
FILE_TKB_K26_HK2 = "K26.HK2.2627.pdf"
FILES_CHUNG = [("TKB HK1 Năm học 2627, Các môn học Giáo dục chính trị 1, Giáo dục chính trụ 2, Pháp luật.pdf", 1),
               ("TKB GDCT1, GDCT2, PL (HK2.2627) - 061126.pdf", 2)]
FILE_LPH = "2627_LPH_HK1_Capnhat05092026_2.pdf"
FILE_THI = "Lịch thi tuần 10-16.xls"
FILE_LDT = "LDT_2627_28042026_FINAL7.3.xlsx"           # Lịch đào tạo cả năm + danh mục ký hiệu


# ============================================================ 1. THỜI KHÓA BIỂU (Excel)
def doc_tkb_excel(path: Path, hk: int) -> list[dict]:
    """Mỗi sheet 'CĐ'/'CĐN': hàng 1 = tên lớp, hàng 2 = buổi, hàng 3 = GVCN,
    rồi 7 khối (Thứ 2..CN) x 6 tiết. Mỗi cột (từ cột 2) là một lớp."""
    ket_qua = []
    xls = pd.ExcelFile(path)
    for ten_sheet in ("CĐ", "CĐN"):
        if ten_sheet not in xls.sheet_names:
            continue
        df = xls.parse(ten_sheet, header=None)
        for c in range(2, df.shape[1]):
            lop = df.iat[1, c]
            if pd.isna(lop) or not str(lop).strip():
                continue
            buoi, gvcn = df.iat[2, c], df.iat[3, c]
            for ngay in range(7):                        # 0 = Thứ 2 ... 6 = Chủ nhật
                dong0 = 5 + ngay * 6                     # dòng đầu của khối ngày đó
                tiet_truoc, bat_dau = None, 1
                for t in range(7):                       # t=6 là "tiết ảo" để chốt tiết cuối
                    o = df.iat[dong0 + t, c] if t < 6 else None
                    o = None if (o is None or pd.isna(o)) else str(o).split("\n")[0].strip()
                    if o != tiet_truoc:                  # gặp ô khác -> chốt buổi học trước đó
                        if tiet_truoc:
                            tach = re.match(r"^(.*?)\s*\((.*)\)\s*$", tiet_truoc)   # 'Môn (Tên GV)'
                            ket_qua.append({
                                "lop": str(lop).strip(), "hk": hk,
                                "buoi": None if pd.isna(buoi) else str(buoi).strip(),
                                "gvcn": None if pd.isna(gvcn) else str(gvcn).strip(),
                                "thu": ngay + 2, "tiet_bd": bat_dau, "tiet_kt": t,
                                "mon": tach.group(1) if tach else tiet_truoc,
                                "gv": tach.group(2) if tach else None})
                        bat_dau, tiet_truoc = t + 1, o
    return ket_qua


# ============================================================ 2. LỊCH PHÒNG (PDF)
def doc_lich_phong_pdf(path: Path) -> list[dict]:
    """PDF 1 trang, bảng rất lớn: nửa trái = buổi SÁNG, nửa phải = buổi CHIỀU.
    Ta dùng TỌA ĐỘ từng từ để dựng lại bảng: dòng (y) x cột tuần (x)."""
    page = pymupdf.open(path)[0]
    tu = [((x0 + x1) / 2, (y0 + y1) / 2, t) for x0, y0, x1, y1, t, *_ in page.get_text("words")]

    # --- tìm ranh giới giữa nửa trái và phải: header có 2 dãy số 1..25
    so_header = [(x, y) for x, y, t in tu if t.isdigit() and 1 <= int(t) <= 25 and 40 < y < 135 and x > 70]
    xs = sorted({round(x, 1) for x, _ in so_header})
    khoang = max(range(1, len(xs)), key=lambda i: xs[i] - xs[i - 1])   # khoảng trống lớn nhất
    ranh_gioi = (xs[khoang] + xs[khoang - 1]) / 2

    ket_qua = []
    for buoi, lo, hi in (("Sáng", 0, ranh_gioi), ("Chiều", ranh_gioi, 9999)):
        dong = defaultdict(list)                         # gom các từ của nửa này thành từng dòng
        for x, y, t in tu:
            if lo <= x < hi:
                dong[round(y / 1.5)].append((x, t))
        cot_x: list[float] = []                          # tọa độ x của 25 cột tuần (section hiện tại)
        for k in sorted(dong):
            tu_dong = sorted(dong[k])
            # dòng dữ liệu: [STT] 'S'/'C' tên-lớp ... (STT có thể bị thiếu ở các dòng sau)
            vt = 1 if tu_dong[0][1].isdigit() else 0
            la_dong_du_lieu = len(tu_dong) >= 4 and tu_dong[vt][1] in ("S", "C")
            so = [(x, t) for x, t in tu_dong if t.isdigit() and 1 <= int(t) <= 25]
            if len(so) >= 20 and not la_dong_du_lieu:    # dòng tiêu đề (1 2 3 ... 25)
                cot_x = [x for x, _ in sorted(so, key=lambda a: int(a[1]))][:25]
                continue
            if not la_dong_du_lieu or not cot_x:
                continue
            ranh_cot_dau = cot_x[0] - 6
            lop = " ".join(t for x, t in tu_dong[vt + 1:] if x < ranh_cot_dau)
            o_tuan = defaultdict(list)
            for x, t in tu_dong[vt + 1:]:
                if x >= ranh_cot_dau:
                    cot = min(range(25), key=lambda i: abs(cot_x[i] - x))   # cột tuần gần nhất
                    o_tuan[cot].append(t)
            if not lop.startswith("CĐ"):                 # bỏ dòng rác (vd. dòng thống kê)
                continue
            for cot, cac_tu in o_tuan.items():
                if cac_tu[0].startswith("CAO"):          # tiêu đề section bị lọt vào ô
                    continue
                ket_qua.append({"lop": lop, "buoi": buoi, "tuan": cot + 1, "ma": " ".join(cac_tu)})
    return ket_qua


# ============================================================ 3. LỊCH THI (Excel)
def doc_lich_thi(path: Path) -> list[dict]:
    df = pd.read_excel(path, sheet_name="HSSV", header=None)
    kq = []
    for _, r in df.iterrows():
        lop, hp, tg, phong = r[0], r[1], r[3], r[4]
        if pd.isna(lop) or pd.isna(tg) or not re.match(r"^CĐ", str(lop)):
            continue
        m = re.search(r"\((\d{2})/(\d{2})/(\d{2})\)", str(tg))
        ngay = f"20{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None
        kq.append({"lop": str(lop).strip(), "hoc_phan": str(hp).strip(), "thoi_gian": str(tg).strip(),
                   "ngay_thi": ngay, "phong": None if pd.isna(phong) else str(phong).strip(),
                   "ghi_chu": None if pd.isna(r[5]) else str(r[5]).strip()})
    return kq


# ============================================================ 3b. LỊCH ĐÀO TẠO NĂM HỌC (Excel)
def chuan_ky_hieu(s: str) -> str:
    """'@ 1' và '@1' là một; 'ƯDIoT' và 'UDIoT' là một: bỏ khoảng trắng, đổi Ư->U, Ơ->O, chữ hoa."""
    s = re.sub(r"\s+", "", str(s)).strip().upper()
    return s.replace("Ư", "U").replace("Ơ", "O")


def doc_ky_hieu(path: Path) -> dict[str, dict]:
    """Sheet2 = 'DANH MỤC CÁC KÝ HIỆU' (171 dòng): ký hiệu -> ý nghĩa (vd TT = Thực tập tốt nghiệp).
    Một ký hiệu có thể xuất hiện ở nhiều bộ môn với nghĩa khác nhau (vd VĐK) -> gộp lại, không ghi đè."""
    df = pd.read_excel(path, sheet_name="Sheet2", header=None)
    kq: dict[str, dict] = {}
    for _, r in df.iterrows():
        if pd.isna(r[1]) or pd.isna(r[2]) or str(r[0]).strip() == "STT":
            continue
        nghia = re.sub(r"\s+", " ", str(r[2])).strip()
        bm = None if pd.isna(r[3]) else str(r[3]).strip()
        k = chuan_ky_hieu(r[1])
        if k not in kq:
            kq[k] = {"ky_hieu": str(r[1]).strip(), "y_nghia": nghia, "bo_mon": bm, "_ds": [(nghia, bm)]}
        elif (nghia, bm) not in kq[k]["_ds"]:
            kq[k]["_ds"].append((nghia, bm))
    for v in kq.values():
        ds = v.pop("_ds")
        if len(ds) > 1:
            v["y_nghia"] = " | ".join(f"{n} ({b})" if b else n for n, b in ds)
            v["bo_mon"] = ", ".join(sorted({b for _, b in ds if b}))
    return kq


def doc_lich_dao_tao(path: Path, ky_hieu: dict) -> list[dict]:
    """Sheet1: mỗi dòng = 1 lớp, mỗi cột (từ cột 4) = 1 tuần của cả năm học (hàng 2 = khoảng ngày,
    hàng 3 = số tuần). Ô = ký hiệu (─ học lý thuyết, TT thực tập, @1 thi HK1, DT dự trữ...).
    Để gọn ta gộp các tuần liên tiếp cùng ký hiệu thành 1 'đợt'."""
    df = pd.read_excel(path, sheet_name="Sheet1", header=None)
    cot = []                                                    # (số cột, ngày đầu, ngày cuối, số tuần)
    for c in range(4, df.shape[1]):
        m = re.match(r"\s*(\d{2})/(\d{2})\s*-\s*(\d{2})/(\d{2})/(\d{2})", str(df.iat[2, c]))
        if not m:
            continue
        d2 = date(2000 + int(m[5]), int(m[4]), int(m[3]))
        d1 = date(d2.year - (1 if int(m[2]) > int(m[4]) else 0), int(m[2]), int(m[1]))   # tuần vắt qua năm
        cot.append((c, d1, d2, df.iat[3, c]))

    # Các cụm như "BẢO VỆ ĐỒ ÁN TỐT NGHIỆP" trong file được viết CHỮ DỌC: mỗi từ nằm ở 1 hàng khác nhau
    # trong cùng 1 cột -> ghép các từ liền nhau theo chiều dọc lại thành 1 cụm.
    TU = set("BẢO VỆ ĐỒ ÁN TỐT NGHIỆP NỘP ĐIỂM TN XÉT CÔNG NHẬN DỰ TRỮ ÔN THI ĐK DTTN LÝ THUYẾT THỰC HÀNH "
             "ĐIỀU KIỆN TẾT ĐINH MÙI".split())
    def la_tu(v):
        return isinstance(v, str) and v.strip() != "" and all(t in TU for t in v.split())
    ghep: dict = {}
    for c, *_ in cot:
        r = 4
        while r < df.shape[0]:
            if la_tu(df.iat[r, c]):
                r2 = r
                while r2 + 1 < df.shape[0] and la_tu(df.iat[r2 + 1, c]):
                    r2 += 1
                if r2 > r:                                      # chuỗi >= 2 từ liên tiếp mới coi là chữ dọc
                    cum = " ".join(str(df.iat[k, c]).strip() for k in range(r, r2 + 1))
                    for k in range(r, r2 + 1):
                        ghep[(k, c)] = cum
                r = r2 + 1
            else:
                r += 1

    kq = []
    for r in range(4, df.shape[0]):
        buoi, p1, p2 = df.iat[r, 1], df.iat[r, 2], df.iat[r, 3]
        if str(buoi).strip() not in ("S", "C") or pd.isna(p1) or pd.isna(p2):
            continue                                            # bỏ dòng tiêu đề khối (CAO ĐẲNG 2023...) và dòng trống
        lop = re.sub(r"\s+", " ", f"{p1} {p2}").strip()
        hien: dict | None = None
        for c, d1, d2, so_tuan in cot + [(None, None, None, None)]:        # phần tử cuối là "mốc chốt"
            o = None if c is None or pd.isna(df.iat[r, c]) else re.sub(r"\s+", " ", str(df.iat[r, c])).strip()
            if c is not None and (r, c) in ghep:
                o = ghep[(r, c)]
            if hien and o == hien["ky_hieu_goc"] and d1 is not None:
                hien["den_ngay"], hien["tuan_cuoi"] = d2.isoformat(), so_tuan      # kéo dài đợt hiện tại
                continue
            if hien:
                kq.append({k: v for k, v in hien.items() if k != "ky_hieu_goc"})
            hien = None
            if o and d1 is not None:
                kh = ky_hieu.get(chuan_ky_hieu(o), {})
                if not kh and (r, c) in ghep:                      # cụm chữ dọc: tự nó đã là mô tả
                    mo_rong = o.replace("DTTN", "dự thi tốt nghiệp")
                    mo_rong = re.sub(r"(?<![A-ZĐ])TN(?![A-ZĐ])", "tốt nghiệp", mo_rong)
                    mo_rong = re.sub(r"(?<![A-ZĐ])ĐK(?![A-ZĐ])", "điều kiện", mo_rong)
                    kh = {"y_nghia": mo_rong.capitalize() + " (ghi chú trong lịch đào tạo)"}
                hien = {"lop": lop, "buoi": str(buoi).strip(), "ky_hieu_goc": o, "ky_hieu": o,
                        "y_nghia": kh.get("y_nghia"), "tu_ngay": d1.isoformat(), "den_ngay": d2.isoformat(),
                        "tuan_dau": so_tuan, "tuan_cuoi": so_tuan}
    return kq


# ============================================================ 4. SINH VIÊN ẢO
def tao_sinh_vien_ao(cac_lop: list[str], moi_lop: int = 3) -> list[dict]:
    """MSSV ảo 10 chữ số: 03 + 2 số khóa + 6 số thứ tự. Tên ảo lấy ngẫu nhiên (seed cố định)."""
    random.seed(42)
    ho = ["Nguyễn", "Trần", "Lê", "Phạm", "Huỳnh", "Võ", "Đặng", "Bùi"]
    dem = ["Văn", "Thị", "Minh", "Hoàng", "Quốc", "Ngọc", "Thanh", "Gia"]
    ten = ["An", "Bình", "Cường", "Dũng", "Hà", "Khoa", "Lan", "Nam", "Phúc", "Quân", "Tâm", "Vy"]
    kq, stt = [], 0
    for lop in sorted(cac_lop):
        m = re.search(r"(\d{2})[A-Z]*$", lop)
        khoa = m.group(1) if m else "00"
        for _ in range(moi_lop):
            stt += 1
            kq.append({"mssv": f"03{khoa}{stt:06d}",
                       "ho_ten": f"{random.choice(ho)} {random.choice(dem)} {random.choice(ten)}",
                       "lop": lop})
    return kq


# ============================================================ MAIN
def cac_file_can() -> list[tuple[str, str]]:
    """[(vai trò, tên file)] mà bước nạp cần có trong thư mục src/ (admin dùng để kiểm tra/thay file)."""
    kq = [(f"Thời khóa biểu học kỳ {hk} (Excel)", ten) for ten, hk in FILES_TKB]
    kq.append(("Thời khóa biểu K26 học kỳ 2 (PDF)", FILE_TKB_K26_HK2))
    kq += [(f"Môn chung GDCT/Pháp luật HK{hk} (PDF)", ten) for ten, hk in FILES_CHUNG]
    kq += [("Lịch phòng học lý thuyết (PDF)", FILE_LPH), ("Lịch thi (Excel)", FILE_THI),
           ("Lịch đào tạo + danh mục ký hiệu (Excel)", FILE_LDT)]
    return kq


def main() -> dict:
    global TUAN_1
    cfg = doc_cau_hinh()
    TUAN_1 = date.fromisoformat(cfg["tuan_1"])
    if TUAN_1.weekday() != 0:
        raise ValueError("Ngày bắt đầu tuần 1 phải là thứ Hai.")
    thieu = [ten for _, ten in cac_file_can() if not (SRC / ten).exists()]
    if thieu:
        raise FileNotFoundError("Thiếu file trong thư mục src/: " + "; ".join(thieu))
    DB.parent.mkdir(parents=True, exist_ok=True)
    tkb = []
    for ten, hk in FILES_TKB:
        d = doc_tkb_excel(SRC / ten, hk)
        print(f"{ten}: {len(d)} buổi học")
        tkb += d
    sv = tao_sinh_vien_ao(sorted({r["lop"] for r in tkb}))     # tạo TRƯỚC khi thêm TKB dạng PDF để MSSV ảo không đổi
    print(f"Sinh viên ảo: {len(sv)}")
    d = doc_tkb_pdf_lop(SRC / FILE_TKB_K26_HK2, 2)
    print(f"{FILE_TKB_K26_HK2}: {len(d)} buổi học, {len({r['lop'] for r in d})} lớp")
    tkb += d
    chung = []
    for ten, hk in FILES_CHUNG:
        d = doc_tkb_chung(SRC / ten, hk)
        print(f"{ten[:40]}...: {len(d)} dòng (môn chung)")
        chung += d
    phong = doc_lich_phong_pdf(SRC / FILE_LPH)
    print(f"Lịch phòng PDF: {len(phong)} ô (lớp x tuần x buổi)")
    thi = doc_lich_thi(SRC / FILE_THI)
    print(f"Lịch thi: {len(thi)} dòng")
    kh = doc_ky_hieu(SRC / FILE_LDT)
    ldt = doc_lich_dao_tao(SRC / FILE_LDT, kh)
    print(f"Lịch đào tạo: {len(ldt)} đợt, {len(kh)} ký hiệu, {len({r['lop'] for r in ldt})} lớp")
    tuan = [{"tuan": i + 1, "tu_ngay": (TUAN_1 + timedelta(7 * i)).isoformat(),
             "den_ngay": (TUAN_1 + timedelta(7 * i + 6)).isoformat()} for i in range(25)]

    tam = DB.with_suffix(".moi")
    if tam.exists():
        tam.unlink()
    con = sqlite3.connect(tam)
    ky_hieu_rows = [{"khoa": k, **v} for k, v in kh.items()]
    for ten_bang, du_lieu in (("tkb", tkb), ("phong_hoc", phong), ("lich_thi", thi),
                              ("tkb_chung", chung), ("sinh_vien", sv), ("tuan", tuan), ("lich_dao_tao", ldt), ("ky_hieu", ky_hieu_rows)):
        pd.DataFrame(du_lieu).to_sql(ten_bang, con, index=False)
    con.execute("CREATE INDEX idx_tkb ON tkb(lop, hk, thu)")
    con.execute("CREATE INDEX idx_ldt ON lich_dao_tao(lop)")
    con.execute("CREATE INDEX idx_ph ON phong_hoc(lop, tuan)")
    from datetime import datetime
    meta = [{"khoa": "nam_hoc", "gia_tri": cfg["nam_hoc"]}, {"khoa": "tuan_1", "gia_tri": cfg["tuan_1"]},
            {"khoa": "het_hk1", "gia_tri": cfg["het_hk1"]},
            {"khoa": "nap_luc", "gia_tri": datetime.now().strftime("%Y-%m-%d %H:%M")}]
    pd.DataFrame(meta).to_sql("meta", con, index=False)
    con.commit()
    con.close()
    import os
    os.replace(tam, DB)                               # thay file cũ bằng file mới trong 1 bước
    print(f"-> {DB}")
    return {"so_tkb": len(tkb), "so_lop": len({r["lop"] for r in tkb}), "so_mon_chung": len(chung),
            "so_phong": len(phong), "so_lich_thi": len(thi), "so_dot_dao_tao": len(ldt),
            "so_sinh_vien_ao": len(sv), "nam_hoc": cfg["nam_hoc"]}


if __name__ == "__main__":
    main()
