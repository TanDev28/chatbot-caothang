"""Nạp CHƯƠNG TRÌNH ĐÀO TẠO của Khoa CNTT vào cơ sở tri thức (RAG).

Nguồn: https://cntt.caothang.edu.vn/dao-tao  (3 chương trình: CNTT, QTM, SCMT; mỗi chương trình gồm mục tiêu, hướng chuyên môn,
chuẩn đầu ra và danh sách học phần của 6 học kỳ).

Quy trình (giống Bước 3-5 của sổ tay): tải trang -> bóc tách -> viết lại thành các đoạn văn tự đủ nghĩa -> embedding -> ChromaDB.
Không cần đổi cơ sở dữ liệu: tri thức mới chỉ là các đoạn thêm vào ChromaDB (giống mọi tài liệu khác của Sổ tay),
và được ghi một dòng vào bảng kb_document để quản trị viên thấy trong trang Admin.

Chạy:  python scripts/nap_cntt.py            (tải trang trực tuyến)
       python scripts/nap_cntt.py tep.html   (dùng tệp HTML đã lưu, để thử không cần mạng)
Chạy lại bất cứ lúc nào để cập nhật khi Khoa sửa chương trình: đoạn cũ cùng tên sẽ được thay thế.
"""
import re
import sys

import requests
from bs4 import BeautifulSoup

URL = "https://cntt.caothang.edu.vn/dao-tao"
NEO = {"ctdt": "#chuong-trinh-dao-tao", "cdr": "#chuan-dau-ra", "mon": "#danh-sach-mon-hoc"}
TEN_KHOA = "Khoa Công nghệ thông tin, Trường Cao đẳng Kỹ thuật Cao Thắng"


def tai_trang(nguon: str | None = None) -> str:
    if nguon:
        return open(nguon, encoding="utf-8").read()
    r = requests.get(URL, timeout=30, headers={"User-Agent": "Mozilla/5.0 (chatbot-sinh-vien-cao-thang)"})
    r.raise_for_status()
    r.encoding = "utf-8"
    return r.text


def _dong(e) -> list[str]:
    return [re.sub(r"\s+", " ", s).strip() for s in e.stripped_strings if s.strip()]


def _sau(dong: list[str], moc: str, dung_truoc: tuple[str, ...] = ()) -> list[str]:
    """Các dòng nằm sau tiêu đề `moc` cho đến khi gặp một tiêu đề khác trong `dung_truoc`."""
    if moc not in dong:
        return []
    kq = []
    for x in dong[dong.index(moc) + 1:]:
        if x in dung_truoc:
            break
        kq.append(x)
    return kq


def boc_tach(html: str) -> dict:
    s = BeautifulSoup(html, "html.parser")
    for t in s(["script", "style", "noscript"]):
        t.decompose()
    ct = {}
    for mat in ("ctdt", "cdr", "mon"):
        sec = s.find(id={"ctdt": "chuong-trinh-dao-tao", "cdr": "chuan-dau-ra", "mon": "danh-sach-mon-hoc"}[mat])
        if sec is None:
            raise ValueError("Cấu trúc trang đã thay đổi: không thấy mục " + mat)
        for div in sec.find_all("div", id=re.compile(r"^education-program-")):
            ma = div["id"].split("-")[2].upper()                          # CNTT, QTM, SCMT
            art = div.find_parent("article")
            tieu = _dong(art)[:6] if art else []
            ten = next((x for x in tieu if x.lower().startswith("cao đẳng")), "")
            cap_nhat = next((x.split(":", 1)[1].strip() for x in tieu if x.lower().startswith("cập nhật")), "")
            d = ct.setdefault(ma, {"ma": ma, "ten": ten, "cap_nhat": cap_nhat})
            d["ten"] = d["ten"] or ten
            d["cap_nhat"] = d["cap_nhat"] or cap_nhat
            dong = _dong(div)
            if mat == "ctdt":
                d["thoi_luong"] = dong[0] if dong else ""
                d["tin_chi"] = dong[2] if len(dong) > 2 else ""
                d["ap_dung"] = dong[4] if len(dong) > 4 else ""
                d["dinh_huong"] = " ".join(_sau(dong, "Định hướng nghề nghiệp", ("Mục tiêu chương trình",)))
                d["muc_tieu"] = _sau(dong, "Mục tiêu chương trình", ("Các hướng chuyên môn",))
                d["huong_chuyen_mon"] = _sau(dong, "Các hướng chuyên môn")
            elif mat == "cdr":
                d["muc_tieu_cdr"] = _sau(dong, "Mục tiêu chương trình", ("Chuẩn đầu ra",))
                d["chuan_dau_ra"] = _sau(dong, "Chuẩn đầu ra")
            else:
                hk = []
                for bang in div.find_all("table"):
                    mon = []
                    for tr in bang.find_all("tr"):
                        o = [re.sub(r"\s+", " ", td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])]
                        if len(o) >= 6 and o[0].isdigit():
                            m = re.match(r"^\[(.+?)\]\s*(.*)$", o[2])          # "[Web/Di động] Công nghệ phần mềm"
                            huong = [h.strip() for h in m.group(1).split("/")] if m else []
                            mon.append({"ten": m.group(2) if m else o[2], "huong": huong,
                                        "tin_chi": int(o[3] or 0), "lt": int(o[4] or 0), "th": int(o[5] or 0)})
                    hk.append(mon)
                d["hoc_ky"] = hk
    return ct


def tao_doan(ct: dict) -> dict[str, list[dict]]:
    """-> {tên tài liệu: [đoạn]}. Mỗi chương trình là 1 'tài liệu' trong cơ sở tri thức."""
    ket_qua = {}
    for ma, d in ct.items():
        ten = d["ten"] or ma
        tieu_de = f"Khoa CNTT – Chương trình đào tạo {ten}"
        ngu_canh = f"{ten} ({ma}), {TEN_KHOA}"
        doan = []

        def them(loai, so, heading, text, neo):
            doan.append({"id": f"cntt-{ma.lower()}__{loai}_{so:02d}", "heading": heading, "text": text, "url": URL + NEO[neo],
                         "embedding_text": f"{tieu_de} › {heading}\n{text}"})

        # 1) Tổng quan
        t = [f"Chương trình đào tạo {ngu_canh}.",
             f"Thời lượng: {d.get('thoi_luong', '')}. Tổng số tín chỉ: {d.get('tin_chi', '')}. Áp dụng từ năm {d.get('ap_dung', '')}.",
             f"Định hướng nghề nghiệp: {d.get('dinh_huong', '')}"]
        if d.get("muc_tieu"):
            t += ["Mục tiêu chương trình:"] + [f"- {x}" for x in d["muc_tieu"]]
        if d.get("huong_chuyen_mon"):
            t += ["Các hướng chuyên môn:"] + [f"- {x}" for x in d["huong_chuyen_mon"]]
        them("ctdt", 0, f"Tổng quan chương trình {ma}", "\n".join(t), "ctdt")

        # 2) Chuẩn đầu ra
        if d.get("chuan_dau_ra"):
            t = [f"Chuẩn đầu ra của chương trình đào tạo {ngu_canh}" + (f" (cập nhật {d['cap_nhat']})" if d.get("cap_nhat") else "") + ".",
                 "Sau khi tốt nghiệp, sinh viên có khả năng:"] + [f"- {x}" for x in d["chuan_dau_ra"]]
            them("cdr", 0, f"Chuẩn đầu ra {ma}", "\n".join(t), "cdr")

        # 3) Kế hoạch học tập từng học kỳ. Học kỳ cuối có "hướng chuyên môn" (Web, Di động, Mạng, AI): môn mang nhãn [Web]...
        #    chỉ thuộc hướng đó; sinh viên chọn MỘT hướng nên tổng tín chỉ = học phần chung + học phần của hướng đã chọn.
        cac_huong = []
        for mon in d.get("hoc_ky", []):
            for m in mon:
                for h in m["huong"]:
                    if h not in cac_huong:
                        cac_huong.append(h)
        tong_chung, tong_huong = 0, {h: 0 for h in cac_huong}
        for i, mon in enumerate(d.get("hoc_ky", []), 1):
            if not mon:
                continue
            chung = [m for m in mon if not m["huong"]]
            tc_chung = sum(m["tin_chi"] for m in chung)
            tong_chung += tc_chung

            def dong_mon(k, m):
                return f"{k}. {m['ten']}: {m['tin_chi']} tín chỉ (lý thuyết LT {m['lt']}, bài tập/thực hành BT/TH {m['th']})"

            t = [f"Kế hoạch học tập {ngu_canh} – Học kỳ {i}" + (f" (cập nhật {d['cap_nhat']})" if d.get("cap_nhat") else "") + ".",
                 f"Học phần chung của học kỳ {i} ({len(chung)} học phần, {tc_chung} tín chỉ):" if cac_huong and any(m["huong"] for m in mon)
                 else f"Các học phần học kỳ {i}:"]
            t += [dong_mon(k, m) for k, m in enumerate(chung, 1)]
            if not (cac_huong and any(m["huong"] for m in mon)):
                t.append(f"Học kỳ {i} có {len(chung)} học phần, tổng cộng {tc_chung} tín chỉ.")
            else:
                t.append("Từ học kỳ này sinh viên học theo MỘT hướng chuyên môn đã chọn; môn có nhãn hướng chỉ thuộc hướng đó.")
                for h in cac_huong:
                    mh = [m for m in mon if h in m["huong"]]
                    if not mh:
                        continue
                    tc_h = sum(m["tin_chi"] for m in mh)
                    tong_huong[h] += tc_h
                    t.append(f"Học phần riêng của hướng {h} trong học kỳ {i} ({len(mh)} học phần, {tc_h} tín chỉ):")
                    t += [dong_mon(k, m) + (f" [dùng chung với hướng {', '.join(x for x in m['huong'] if x != h)}]"
                                           if len(m["huong"]) > 1 else "") for k, m in enumerate(mh, 1)]
                    t.append(f"Học kỳ {i} theo hướng {h}: {tc_chung} (chung) + {tc_h} (hướng {h}) = {tc_chung + tc_h} tín chỉ.")
            them("hk", i, f"Học kỳ {i} – danh sách học phần {ma}", "\n".join(t), "mon")
        if cac_huong:
            t = [f"Tổng số tín chỉ theo từng hướng chuyên môn của {ngu_canh} (học phần chung + học phần của hướng, tính theo bảng học phần trên website):"]
            t += [f"- Hướng {h}: {tong_chung} (chung) + {tong_huong[h]} (riêng hướng) = {tong_chung + tong_huong[h]} tín chỉ" for h in cac_huong]
            t.append(f"Lưu ý: các tổng trên được cộng từ những học phần có trong bảng; website ghi tổng số tín chỉ toàn chương trình là "
                     f"{d.get('tin_chi', '')}. Hai con số không bằng nhau và website không giải thích chênh lệch, nên khi cần con số "
                     "chính thức hãy liên hệ Khoa CNTT hoặc Phòng Đào tạo.")
            them("huong", 0, f"Các hướng chuyên môn và tổng tín chỉ {ma}", "\n".join(t), "mon")
        if not cac_huong and d.get("hoc_ky"):
            tong = sum(m["tin_chi"] for hk in d["hoc_ky"] for m in hk)
            them("huong", 0, f"Tổng tín chỉ {ma}",
                 f"Tổng số tín chỉ cộng từ các học phần được liệt kê của {ngu_canh}: {tong} tín chỉ. Website ghi tổng số tín chỉ toàn "
                 f"chương trình là {d.get('tin_chi', '')}. Hai con số không bằng nhau và website không giải thích chênh lệch, nên khi cần "
                 "con số chính thức hãy liên hệ Khoa CNTT hoặc Phòng Đào tạo.", "mon")
        ds = []
        for i, mon in enumerate(d.get("hoc_ky", []), 1):
            ds.append(f"Học kỳ {i}: " + "; ".join((f"[{'/'.join(m['huong'])}] " if m["huong"] else "") + m["ten"] for m in mon) + ".")
        them("tom", 0, f"Tóm tắt các học kỳ {ma}",
             f"Tóm tắt các học phần theo học kỳ của {ngu_canh} (nhãn trong ngoặc vuông là hướng chuyên môn):\n" + "\n".join(ds), "mon")
        # 4) Mỗi học phần một đoạn nhỏ: câu hỏi cấp môn học ("môn X mấy tín chỉ, học kỳ nào") khớp đúng đoạn này.
        #    (Đo được: chỉ dùng đoạn dài cả học kỳ thì câu hỏi cấp môn học bị trượt vì đoạn dài làm loãng vector.)
        stt = 0
        for i, mon in enumerate(d.get("hoc_ky", []), 1):
            for m in mon:
                stt += 1
                huong = (f", chỉ thuộc hướng chuyên môn {' và '.join(m['huong'])}" if m["huong"] else "")
                text = (f"Học phần {m['ten']} của chương trình đào tạo {ngu_canh}: {m['tin_chi']} tín chỉ "
                        f"(lý thuyết LT {m['lt']}, bài tập/thực hành BT/TH {m['th']}), học ở học kỳ {i}{huong}.")
                doan.append({"id": f"cntt-{ma.lower()}__mon_{stt:03d}", "heading": f"Học phần {m['ten']} ({ma}, học kỳ {i})", "text": text,
                             "url": URL + NEO["mon"], "embedding_text": f"{tieu_de} › Học phần {m['ten']}\n{text}"})
        ket_qua[tieu_de] = doan
    return ket_qua


def main():
    nguon = sys.argv[1] if len(sys.argv) > 1 else None
    ct = boc_tach(tai_trang(nguon))
    if not ct:
        raise SystemExit("Không bóc tách được chương trình nào, kiểm tra lại trang nguồn.")
    tai_lieu = tao_doan(ct)
    for ma, d in ct.items():
        tc = [sum(m["tin_chi"] for m in hk if not m["huong"]) for hk in d.get("hoc_ky", [])]
        hs = sorted({h for hk in d.get("hoc_ky", []) for m in hk for h in m["huong"]})
        tg = {h: sum(m["tin_chi"] for hk in d.get("hoc_ky", []) for m in hk if h in m["huong"]) for h in hs}
        print(f"{ma}: {d['ten']} | website ghi {d.get('tin_chi')} tín chỉ | chung theo học kỳ {tc} = {sum(tc)} | hướng: "
              + (", ".join(f"{h} {sum(tc) + v} (= {sum(tc)}+{v})" for h, v in tg.items()) or "không có"))
    import admin_upload
    import tai_khoan
    for tieu_de, doan in tai_lieu.items():
        kq = admin_upload.them_chunks(tieu_de, doan)
        tai_khoan.ghi_tai_lieu(tieu_de, URL, None, 0, kq["so_chunk"])
        print(f"  + {tieu_de}: {kq['so_chunk']} đoạn")
    print("Tổng số đoạn trong cơ sở tri thức:", kq["tong_chunk_trong_db"])


if __name__ == "__main__":
    main()
