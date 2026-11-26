"""BƯỚC 8a: Các hàm tra cứu lịch học / phòng / lịch thi từ SQLite (data/lich.db).

Dữ liệu thật của trường chỉ có theo LỚP (không có MSSV), nên:
  - Cách tra CHÍNH: theo tên lớp, ví dụ "CĐ CNTT 24AI" (gõ thường, thiếu dấu, thiếu "CĐ" đều được).
  - Cách tra PHỤ: theo MSSV -> bảng `sinh_vien` là cơ sở dữ liệu ẢO (MSSV -> lớp) để mô phỏng
    hệ thống quản lý sinh viên thật của trường. Sau đó vẫn tra lịch của lớp.

Chạy thử không cần LLM:   python scripts/lich_tools.py
"""
import re
import sqlite3
import unicodedata
from datetime import date, datetime, timedelta

from config import ROOT

DB = ROOT / "data" / "lich.db"
_MAC_DINH = {"nam_hoc": "2026-2027", "tuan_1": "2026-08-24", "het_hk1": "2027-02-14", "nap_luc": None}


def lay_meta() -> dict:
    """Năm học / mốc tuần 1 / hết HK1 / thời điểm nạp, đọc từ bảng meta trong lich.db (do buoc7 ghi)."""
    kq = dict(_MAC_DINH)
    try:
        con = sqlite3.connect(DB)
        try:
            kq.update({k: v for k, v in con.execute("SELECT khoa, gia_tri FROM meta")})
        finally:
            con.close()
    except sqlite3.Error:
        pass
    return kq


def moc_thoi_gian() -> tuple[date, date]:
    m = lay_meta()
    return date.fromisoformat(m["tuan_1"]), date.fromisoformat(m["het_hk1"])


def hoc_ky_hien_tai(d: date | None = None) -> int:
    return 1 if (d or date.today()) <= moc_thoi_gian()[1] else 2
TEN_THU = {2: "Thứ Hai", 3: "Thứ Ba", 4: "Thứ Tư", 5: "Thứ Năm", 6: "Thứ Sáu", 7: "Thứ Bảy", 8: "Chủ nhật"}
# Dữ liệu không có giờ bắt đầu/kết thúc của từng tiết nên ta chỉ trả số tiết, không bịa giờ.


def _ket_noi():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row            # cho phép đọc cột theo tên
    return con


# ------------------------------------------------------------------ tìm lớp "mờ"
def chuan_hoa(s: str) -> str:
    """'CĐ CNTT 24AI' -> 'cdcntt24ai' (bỏ dấu, khoảng trắng, ký tự lạ) để so khớp không phân biệt cách gõ."""
    s = (s or "").replace("Đ", "D").replace("đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s.lower())


def danh_sach_lop() -> list[str]:
    con = _ket_noi()
    try:
        return [r[0] for r in con.execute(
            "SELECT lop FROM tkb UNION SELECT lop FROM lich_dao_tao UNION SELECT lop FROM tkb_chung ORDER BY lop")]
    finally:
        con.close()


def tim_lop(q: str) -> tuple[str | None, list[str]]:
    """Trả về (lớp, gợi_ý). Khớp đúng 1 lớp -> (lớp, []). Mơ hồ -> (None, [các lớp gần đúng])."""
    qn = chuan_hoa(q)
    if len(qn) < 3:
        return None, []
    lop_all = danh_sach_lop()
    chuan = {l: chuan_hoa(l) for l in lop_all}
    dung = [l for l, n in chuan.items() if n == qn]
    if dung:
        return dung[0], []
    chua = [l for l, n in chuan.items() if qn in n or n in qn]
    if len(chua) == 1:
        return chua[0], []
    return None, chua[:8]


def kiem_tra_mssv(mssv: str) -> str | None:
    """None nếu MSSV hợp lệ, ngược lại là câu báo lỗi (đúng như đặc tả Use Case)."""
    if not re.fullmatch(r"\d{10}", (mssv or "").strip()):
        return "Vui lòng nhập MSSV gồm 10 chữ số."
    return None


def _xac_dinh_lop(lop: str | None, mssv: str | None):
    """Từ tên lớp hoặc MSSV -> (lớp, thông tin SV hoặc None) hoặc {'loi':...}."""
    if lop and lop.strip():
        ten, goi_y = tim_lop(lop)
        if ten:
            return ten, None
        if goi_y:
            return {"loi": f"Có nhiều lớp phù hợp với '{lop}', bạn muốn lớp nào?", "goi_y": goi_y}, None
        return {"loi": f"Không tìm thấy lớp '{lop}' trong dữ liệu lịch của năm học 2026-2027 (lớp đã tốt nghiệp hoặc chưa có lịch)."}, None
    if mssv and mssv.strip():
        loi = kiem_tra_mssv(mssv)
        if loi:
            return {"loi": loi}, None
        con = _ket_noi()
        try:
            sv = con.execute("SELECT ho_ten, lop FROM sinh_vien WHERE mssv=?", (mssv.strip(),)).fetchone()
        finally:
            con.close()
        if sv is None:
            return {"loi": f"Không tìm thấy sinh viên có MSSV {mssv}."}, None
        return sv["lop"], dict(sv)
    return {"loi": "Cần cho biết lớp (ví dụ 'CĐ CNTT 24AI') hoặc MSSV để tra cứu."}, None


def _doc_ngay(ngay: str | None) -> date:
    return date.today() if not ngay else datetime.strptime(ngay.strip(), "%Y-%m-%d").date()


def _y_nghia_ma(con, ma: str | None) -> str | None:
    """Giải nghĩa 1 ô trong lịch phòng: số phòng, hoặc ký hiệu trong danh mục (TT, DT, @3...)."""
    if not ma:
        return None
    if re.fullmatch(r"[A-F]\d\.\d+\*?", ma.strip()):
        return "Số phòng học lý thuyết"
    r = con.execute("SELECT y_nghia FROM ky_hieu WHERE khoa=?", (re.sub(r"\s+", "", ma).upper().replace("Ư", "U"),)).fetchone()
    return r["y_nghia"] if r else None


# ------------------------------------------------------------------ LỊCH HỌC
def lich_hoc(lop: str | None = None, mssv: str | None = None, ngay: str | None = None, hk: int | None = None) -> dict:
    """Lịch học + phòng của một lớp trong 1 ngày (mặc định hôm nay)."""
    ten_lop, sv = _xac_dinh_lop(lop, mssv)
    if isinstance(ten_lop, dict):
        return ten_lop                                   # đây là dict báo lỗi
    try:
        d = _doc_ngay(ngay)
    except ValueError:
        return {"loi": "Ngày không hợp lệ, cần định dạng YYYY-MM-DD (ví dụ 2026-11-13)."}

    tuan_1, _ = moc_thoi_gian()
    hk = hk if hk in (1, 2) else hoc_ky_hien_tai(d)     # hk do sinh viên chọn trên giao diện; không chọn thì tự suy theo ngày
    thu = d.weekday() + 2                               # Python: Thứ 2 = 0  ->  ta dùng Thứ 2 = 2
    tuan = (d - tuan_1).days // 7 + 1                   # tuần thứ mấy của HK1 (25 tuần)

    con = _ket_noi()
    try:
        buoi_hoc = [dict(r) for r in con.execute(
            "SELECT buoi, tiet_bd, tiet_kt, mon, gv FROM tkb WHERE lop=? AND hk=? AND thu=? ORDER BY tiet_bd",
            (ten_lop, hk, thu))]
        kq = {"lop": ten_lop, "ngay": d.isoformat(), "thu": TEN_THU[thu], "hoc_ky": hk, "tuan": tuan,
              "cac_buoi_hoc": buoi_hoc}
        if hk == 1 and 1 <= tuan <= 25 and buoi_hoc:
            buoi = buoi_hoc[0]["buoi"]
            r = con.execute("SELECT ma FROM phong_hoc WHERE lop=? AND tuan=? AND buoi=?",
                            (ten_lop, tuan, buoi)).fetchone()
            ma = r["ma"] if r else None
            kq["phong_tuan_nay"] = ma
            kq["y_nghia_ma_phong"] = _y_nghia_ma(con, ma)
            kq["ghi_chu_phong"] = (f"Theo Lịch phòng học lý thuyết (tuần {tuan}, buổi {buoi}). Nếu mã dạng C4.3, B2.4 "
                                   "thì đó là số phòng; nếu là mã khác thì xem y_nghia_ma_phong (không phải phòng lý thuyết).")
        # Môn học CHUNG của nhiều lớp (Giáo dục chính trị 1, 2, Pháp luật): lịch ghi theo "tuần số n" nên so khớp theo số tuần
        chung = []
        for r in con.execute("SELECT mon, gv, buoi, phong, hinh_thuc, tuan, tiet_bd, tiet_kt, tu_ngay, den_ngay FROM tkb_chung "
                             "WHERE lop=? AND hk=? AND thu=? ORDER BY tiet_bd", (ten_lop, hk, thu)):
            tuan_ds = {(t - 1) % 52 + 1 for t in map(int, r["tuan"].split(","))}      # tuần 52 -> 1.. (năm học vòng lại)
            if tuan in tuan_ds or tuan + 52 in {int(t) for t in r["tuan"].split(",")}:
                chung.append({k: r[k] for k in ("mon", "gv", "hinh_thuc", "phong", "tiet_bd", "tiet_kt")})
        if chung:
            kq["mon_hoc_chung"] = chung
            kq["ghi_chu_mon_chung"] = ("Môn chung (Giáo dục chính trị/Pháp luật) học ghép nhiều lớp; tiết của các môn này "
                                       "đánh số theo bảng riêng (có thể tới tiết 12). hinh_thuc cho biết trực tiếp hay trực tuyến.")
        if not buoi_hoc and not chung:
            kq["thong_bao"] = "Không có tiết học theo thời khóa biểu trong ngày này."
        return kq
    finally:
        con.close()


# ------------------------------------------------------------------ LỊCH THI
def lich_thi(lop: str | None = None, mssv: str | None = None) -> dict:
    ten_lop, sv = _xac_dinh_lop(lop, mssv)
    if isinstance(ten_lop, dict):
        return ten_lop
    con = _ket_noi()
    try:
        thi = [dict(r) for r in con.execute(
            "SELECT hoc_phan, thoi_gian, phong, ghi_chu FROM lich_thi WHERE lop=? ORDER BY ngay_thi",
            (ten_lop,))]
        return {"lop": ten_lop, "lich_thi": thi,
                "thong_bao": None if thi else "Chưa có lịch thi của lớp này trong dữ liệu (lịch thi tuần 10-16)."}
    finally:
        con.close()


# ------------------------------------------------------------------ KẾ HOẠCH ĐÀO TẠO (cả năm học)
def ke_hoach_dao_tao(lop: str | None = None, mssv: str | None = None, loai: str | None = None) -> dict:
    """Các 'đợt' trong năm học của lớp: học lý thuyết, thi học kỳ, dự trữ, thực tập tốt nghiệp...
    `loai` lọc theo ý nghĩa, ví dụ "thực tập", "thi", "dự trữ". Bỏ trống: trả các đợt trừ tuần học lý thuyết."""
    ten_lop, sv = _xac_dinh_lop(lop, mssv)
    if isinstance(ten_lop, dict):
        return ten_lop
    con = _ket_noi()
    try:
        cac_dot = [dict(r) for r in con.execute(
            "SELECT ky_hieu, y_nghia, tu_ngay, den_ngay, tuan_dau, tuan_cuoi FROM lich_dao_tao "
            "WHERE lop=? ORDER BY tu_ngay", (ten_lop,))]
    finally:
        con.close()
    if not cac_dot:
        return {"lop": ten_lop, "thong_bao": "Chưa có kế hoạch đào tạo của lớp này trong dữ liệu."}

    ln = chuan_hoa(loai or "")
    chon = []
    for d in cac_dot:
        nghia, kh = chuan_hoa(d["y_nghia"] or ""), chuan_hoa(d["ky_hieu"])
        if ln:
            khop = ln in nghia or (kh and ln in kh)
            if "thuctap" in ln:                       # trong danh mục, "TT ..." là viết tắt của "Thực tập ..."
                khop = khop or (d["y_nghia"] or "").startswith("TT ") or d["ky_hieu"] == "TT"
        else:
            khop = d["ky_hieu"] not in ("─", "─o")    # mặc định bỏ các tuần học lý thuyết cho gọn
        if khop:
            chon.append(d)

    hom_nay = date.today().isoformat()
    for d in chon:
        d["trang_thai"] = ("đã qua" if d["den_ngay"] < hom_nay else
                           "đang diễn ra" if d["tu_ngay"] <= hom_nay else "sắp tới")
    kq = {"lop": ten_lop, "hom_nay": hom_nay, "loai_loc": loai or "(tất cả, trừ tuần học lý thuyết)",
          "cac_dot": chon[:40],
          "chu_thich": ("Mỗi đợt gồm các tuần liên tiếp. Ký hiệu 'TT' = Thực tập tốt nghiệp, 'DT' = tuần dự trữ, "
                        "'@n' = thi học kỳ n, 'Ⓡ' = tuần tự học. Đợt có y_nghia = null là ký hiệu chưa có trong "
                        "danh mục (có thể là ghi chú của ô gộp), đừng suy diễn ý nghĩa của nó.")}
    if not chon:
        kq["thong_bao"] = (f"Kế hoạch đào tạo của lớp {ten_lop} KHÔNG có đợt nào khớp '{loai}' (không có nghĩa là lớp không có; "
                           "có thể nhà trường chưa ghi vào lịch đào tạo). Đừng đoán ngày; hãy nói rõ điều này, nêu các đợt lớp đang có "
                           "(cac_dot_khac) và các lớp có đợt này (lop_co_dot_nay) rồi hướng dẫn liên hệ Phòng Đào tạo.")
        kq["cac_dot_khac"] = [d for d in cac_dot if d["ky_hieu"] not in ("─", "─o")][:15]
        if ln:
            con = _ket_noi()
            try:
                cac_lop = [dict(r) for r in con.execute(
                    "SELECT lop, y_nghia, tu_ngay, den_ngay FROM lich_dao_tao WHERE y_nghia IS NOT NULL ORDER BY lop, tu_ngay")]
            finally:
                con.close()
            co = [r for r in cac_lop if ln in chuan_hoa(r["y_nghia"])]
            kq["lop_co_dot_nay"] = [f'{r["lop"]}: {r["y_nghia"].split(" (")[0]} {r["tu_ngay"]} đến {r["den_ngay"]}' for r in co[:25]]
    return kq


# ------------------------------------------------------------------ LỊCH DẠY CỦA GIẢNG VIÊN
_TIEN_TO = {"co", "thay", "gv", "giangvien", "giaovien", "ts", "ths", "pgs", "gs", "ck"}


def _khop_ten_gv(truy_van: list[str], gv_viet_tat: str) -> bool:
    """TKB ghi giảng viên dạng viết tắt 'N T T Thuận' = Nguyễn Thị Thanh Thuận.
    Khớp khi: cùng tên (từ cuối) và các chữ viết tắt lần lượt là phần đầu của các từ trong họ tên đầy đủ."""
    a = [chuan_hoa(t) for t in re.sub(r"\(.*?\)", " ", gv_viet_tat).split()]
    a = [t for t in a if t]
    if not a or not truy_van or a[-1] != truy_van[-1]:
        return False
    day_du = truy_van[:-1]
    if not day_du:
        return True                                    # chỉ có tên (vd "Thuận") -> mọi giảng viên cùng tên đều là ứng viên
    i = 0
    for ch in a[:-1]:                                  # mỗi chữ viết tắt phải khớp 1 từ (theo thứ tự) trong họ tên đầy đủ
        while i < len(day_du) and not day_du[i].startswith(ch):
            i += 1
        if i == len(day_du):
            return False
        i += 1
    return True


def lich_giang_vien(ten: str, ngay: str | None = None, hk: int | None = None) -> dict:
    """Lớp và lịch dạy của một giảng viên theo thời khóa biểu (ngày để lọc theo thứ, bỏ trống = cả tuần)."""
    tu = [chuan_hoa(t) for t in (ten or "").split()]
    tu = [t for t in tu if t and t not in _TIEN_TO]
    if not tu:
        return {"loi": "Cần cho biết họ tên giảng viên (ví dụ 'Nguyễn Thị Thanh Thuận')."}
    try:
        thu_loc = (_doc_ngay(ngay).weekday() + 2) if ngay else None
    except ValueError:
        return {"loi": "Ngày không hợp lệ, cần định dạng YYYY-MM-DD."}
    hk_hien_tai = hoc_ky_hien_tai(_doc_ngay(ngay) if ngay else None)
    con = _ket_noi()
    try:
        cac_gv = [r[0] for r in con.execute("SELECT DISTINCT gv FROM tkb WHERE gv IS NOT NULL")]
        khop = sorted(g for g in cac_gv if _khop_ten_gv(tu, g))
        chu_nhiem = [dict(r) for r in con.execute("SELECT DISTINCT gvcn, lop FROM tkb WHERE gvcn IS NOT NULL")
                     if [chuan_hoa(t) for t in r["gvcn"].split()] == tu or
                     ([chuan_hoa(t) for t in r["gvcn"].split()][-1:] == tu[-1:] and len(tu) == 1)]
        lop_cn = sorted({d["lop"] for d in chu_nhiem if [chuan_hoa(t) for t in d["gvcn"].split()] == tu})
        buoi_day = []
        for g in khop:
            sql = ("SELECT lop, hk, thu, buoi, tiet_bd, tiet_kt, mon FROM tkb WHERE gv=?" +
                   (" AND thu=?" if thu_loc else "") + " ORDER BY hk, thu, tiet_bd")
            for r in con.execute(sql, (g,) + ((thu_loc,) if thu_loc else ())):
                buoi_day.append({"ten_trong_tkb": g, "hoc_ky": r["hk"], "lop": r["lop"], "thu": TEN_THU[r["thu"]], "buoi": r["buoi"],
                                 "tiet": f"{r['tiet_bd']}-{r['tiet_kt']}", "mon": r["mon"]})
        chung = []
        for r in con.execute("SELECT lop, mon, gv, thu, tuan, tiet_bd, tiet_kt, hinh_thuc FROM tkb_chung"):
            if r["gv"] and [chuan_hoa(t) for t in r["gv"].split()] == tu:
                chung.append({"lop": r["lop"], "mon": r["mon"], "thu": TEN_THU[r["thu"]], "tuan": r["tuan"],
                              "tiet": f"{r['tiet_bd']}-{r['tiet_kt']}", "hinh_thuc": r["hinh_thuc"]})
    finally:
        con.close()
    if hk in (1, 2):
        buoi_day = [b for b in buoi_day if b["hoc_ky"] == hk]
    if not khop and not lop_cn and not chung:
        return {"thong_bao": f"Không tìm thấy giảng viên '{ten}' trong thời khóa biểu (TKB chỉ có tên viết tắt; "
                             "hãy thử họ tên đầy đủ hoặc kiểm tra chính tả)."}
    kq = {"hoc_ky_hien_tai": hk_hien_tai, "giang_vien_tim": ten,
          "cac_ten_viet_tat_khop": khop,
          "luu_y": ("TKB chỉ ghi tên viết tắt nên có thể có nhiều giảng viên trùng ký hiệu; các tên khớp ở trên là những "
                    "trường hợp có thể. Hãy nói rõ với người hỏi điều này nếu có nhiều hơn 1 tên khớp."),
          "chu_nhiem_cac_lop": lop_cn,
          "lich_day": buoi_day[:80], "mon_chung": chung[:40]}
    if len(buoi_day) > 80:
        kq["ghi_chu"] = f"Chỉ hiển thị 80/{len(buoi_day)} buổi đầu."
    return kq


# ------------------------------------------------------------------ TRA THEO PHÒNG HỌC
def lich_phong(phong: str, ngay: str | None = None, tuan: int | None = None) -> dict:
    """Các lớp học ở một phòng lý thuyết (vd C4.2) trong một tuần. Nguồn: Lịch phòng học lý thuyết (theo tuần và buổi)."""
    khoa = chuan_hoa(phong)
    if len(khoa) < 3:
        return {"loi": "Cần cho biết mã phòng, ví dụ C4.2 hoặc B2.4."}
    try:
        d = _doc_ngay(ngay)
    except ValueError:
        return {"loi": "Ngày không hợp lệ, cần định dạng YYYY-MM-DD."}
    tuan_1, _ = moc_thoi_gian()
    t = tuan if tuan else (d - tuan_1).days // 7 + 1
    con = _ket_noi()
    try:
        cac_ma = [r[0] for r in con.execute("SELECT DISTINCT ma FROM phong_hoc")]
        ma_khop = [m for m in cac_ma if m and chuan_hoa(m.rstrip("*")) == khoa]
        if not ma_khop:
            gan = sorted(m for m in cac_ma if m and khoa[:2] == chuan_hoa(m)[:2] and re.fullmatch(r"[A-F]\d\.\d+\*?", m))
            return {"thong_bao": f"Không có phòng '{phong}' trong Lịch phòng học lý thuyết.",
                    "mot_so_phong_cung_khu": gan[:15]}
        ds = ",".join("?" * len(ma_khop))
        trong_tuan = [dict(r) for r in con.execute(
            f"SELECT lop, buoi, ma FROM phong_hoc WHERE tuan=? AND ma IN ({ds}) ORDER BY buoi, lop", (t, *ma_khop))]
        cac_tuan_khac = [dict(r) for r in con.execute(
            f"SELECT tuan, buoi, lop FROM phong_hoc WHERE ma IN ({ds}) ORDER BY tuan, buoi", ma_khop)]
        tu, den = tuan_1 + timedelta(7 * (t - 1)), tuan_1 + timedelta(7 * (t - 1) + 6)
    finally:
        con.close()
    kq = {"phong": ma_khop[0], "tuan": t, "tu_ngay": tu.isoformat(), "den_ngay": den.isoformat(),
          "cac_lop_trong_tuan": trong_tuan,
          "luu_y": ("Lịch phòng chỉ cho biết lớp nào dùng phòng ở TUẦN và BUỔI (sáng/chiều), không có ngày/tiết cụ thể; "
                    "chỉ phủ khoảng một nửa số lớp và chỉ học kỳ 1. Không có dòng nào KHÔNG có nghĩa phòng chắc chắn trống.")}
    if not trong_tuan:
        kq["thong_bao"] = f"Không có lớp nào được xếp vào phòng {ma_khop[0]} ở tuần {t} theo Lịch phòng."
        kq["cac_tuan_phong_nay_duoc_dung"] = cac_tuan_khac[:30]
    return kq


def lich_phong_trong(khu_vuc: str, ngay: str | None = None, buoi: str | None = None) -> dict:
    """Phòng lý thuyết CHƯA có lớp nào xếp trong tuần chứa `ngay` (theo Lịch phòng), cho từng buổi.
    khu_vuc: 'C4' (cả dãy C4.x), 'C4.1 đến C4.6' (khoảng), hoặc 'C4.2' (một phòng)."""
    ma = re.findall(r"[A-Fa-f]\d(?:\.\d+)?", khu_vuc or "")
    if not ma:
        return {"loi": "Cần cho biết khu vực/phòng, ví dụ 'C4', 'C4.1 đến C4.6' hoặc 'B2'."}
    try:
        d = _doc_ngay(ngay)
    except ValueError:
        return {"loi": "Ngày không hợp lệ, cần định dạng YYYY-MM-DD."}
    tuan_1, _ = moc_thoi_gian()
    t = (d - tuan_1).days // 7 + 1
    con = _ket_noi()
    try:
        tat_ca = sorted({m.rstrip("*") for (m,) in con.execute("SELECT DISTINCT ma FROM phong_hoc")
                         if m and re.fullmatch(r"[A-F]\d\.\d+\*?", m)}, key=lambda x: (x[:2], int(x.split(".")[1])))
        pre = [m.upper() for m in ma]
        if len(pre) >= 2 and "." in pre[0] and "." in pre[1] and pre[0][:2] == pre[1][:2]:
            lo, hi = sorted(int(x.split(".")[1]) for x in pre[:2])
            can_xet = [p for p in tat_ca if p[:2] == pre[0][:2] and lo <= int(p.split(".")[1]) <= hi]
        else:
            can_xet = [p for p in tat_ca if any(p == x or (("." not in x) and p.startswith(x + ".")) for x in pre)]
        if not can_xet:
            return {"thong_bao": f"Không có phòng nào khớp '{khu_vuc}' trong Lịch phòng học lý thuyết.",
                    "cac_khu_co_trong_du_lieu": sorted({p[:2] for p in tat_ca})}
        dung = {}                                        # (phòng, buổi) -> các lớp
        for r in con.execute("SELECT ma, buoi, lop FROM phong_hoc WHERE tuan=?", (t,)):
            if r["ma"]:
                dung.setdefault((r["ma"].rstrip("*"), r["buoi"]), []).append(r["lop"])
    finally:
        con.close()
    cac_buoi = [buoi] if buoi in ("Sáng", "Chiều") else ["Sáng", "Chiều"]
    kq_phong = []
    for p in can_xet:
        kq_phong.append({"phong": p, **{b: ("CÓ LỚP: " + ", ".join(dung[(p, b)]) if (p, b) in dung else "chưa có lớp nào xếp")
                                        for b in cac_buoi}})
    return {"tuan": t, "tu_ngay": (tuan_1 + timedelta(7 * (t - 1))).isoformat(),
            "den_ngay": (tuan_1 + timedelta(7 * (t - 1) + 6)).isoformat(), "cac_phong": kq_phong,
            "luu_y": ("Chỉ dựa trên Lịch phòng học lý thuyết (xếp theo TUẦN và BUỔI, không có ngày/tiết), mới phủ khoảng "
                      "một nửa số lớp và chỉ học kỳ 1. 'Chưa có lớp nào xếp' nghĩa là CHƯA THẤY trong dữ liệu, không bảo đảm "
                      "phòng trống; sinh viên nên xác nhận với Phòng Đào tạo/bảo vệ trước khi vào học.")}


def tra_ky_hieu(tu_khoa: str) -> dict:
    """Giải nghĩa ký hiệu trong danh mục + liệt kê các lớp có đợt mang ký hiệu/ý nghĩa đó."""
    k = chuan_hoa(tu_khoa)
    khoa_tho = re.sub(r"\s+", "", tu_khoa or "").upper().replace("Ư", "U")           # giữ nguyên ký tự đặc biệt: "@3", "Ⓡ"
    if len(k) < 2 and len(khoa_tho) < 2:
        return {"loi": "Cần cho biết ký hiệu hoặc từ khóa cần tra (ví dụ HTCAM, TT, PXĐT, @3)."}
    con = _ket_noi()
    try:
        chinh_xac = [dict(r) for r in con.execute("SELECT ky_hieu, y_nghia, bo_mon FROM ky_hieu WHERE khoa=?", (khoa_tho,))]
        if chinh_xac:                                                                       # khớp đúng ký hiệu (kể cả "@3")
            lich = []
            for d in chinh_xac[:5]:
                for r in con.execute("SELECT lop, tu_ngay, den_ngay, tuan_dau, tuan_cuoi FROM lich_dao_tao WHERE REPLACE(ky_hieu, ' ', '')=? ORDER BY tu_ngay", (re.sub(r"\s+", "", d["ky_hieu"]),)):
                    lich.append({"ky_hieu": d["ky_hieu"], **dict(r)})
            return {"ky_hieu_khop": chinh_xac, "cac_lop_va_thoi_gian": lich[:30] or "Chưa có lớp nào xếp ký hiệu này trong kế hoạch đào tạo năm học 2026-2027."}
        dm = [dict(r) for r in con.execute("SELECT ky_hieu, y_nghia, bo_mon FROM ky_hieu")]
        khop = [d for d in dm if chuan_hoa(d["ky_hieu"]) == k] or                [d for d in dm if k in chuan_hoa(d["ky_hieu"]) or k in chuan_hoa(d["y_nghia"])]
        if not khop:
            return {"thong_bao": f"Không có ký hiệu nào khớp '{tu_khoa}' trong danh mục ký hiệu của lịch đào tạo."}
        kq = {"ky_hieu_khop": khop[:10]}
        lich = []
        for d in khop[:5]:
            for r in con.execute("SELECT lop, tu_ngay, den_ngay, tuan_dau, tuan_cuoi FROM lich_dao_tao "
                                 "WHERE REPLACE(ky_hieu, ' ', '')=? ORDER BY tu_ngay", (re.sub(r"\s+", "", d["ky_hieu"]),)):
                lich.append({"ky_hieu": d["ky_hieu"], **dict(r)})
        kq["cac_lop_va_thoi_gian"] = lich[:30] or "Chưa có lớp nào xếp ký hiệu này trong kế hoạch đào tạo năm học 2026-2027."
        return kq
    finally:
        con.close()


if __name__ == "__main__":                              # tự kiểm tra
    import json
    for q in ("cđ cntt 24ai", "cntt24ai", "ck 25", "xyz"):
        print(q, "->", tim_lop(q))
    print(json.dumps(lich_hoc(lop="cđ cntt 24ai", ngay="2026-11-13"), ensure_ascii=False, indent=1)[:700])
    print(json.dumps(ke_hoach_dao_tao(lop="cntt 24ai", loai="thực tập"), ensure_ascii=False, indent=1)[:900])
    print(lich_hoc(mssv="123"))
    print(lich_hoc())
