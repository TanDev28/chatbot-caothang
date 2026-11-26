"""Sinh docs/CamNang_BaoVe.md từ mẫu scripts/mau_cam_nang.md + số liệu thật trong data/eval/ và data/intent/.
Chạy lại sau mỗi lần đánh giá:  python scripts/xuat_cam_nang.py"""
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from config import MAX_DISTANCE, MIN_TFIDF          # noqa: E402

E = ROOT / "data" / "eval"
doc = lambda p: json.loads(p.read_text(encoding="utf-8"))      # noqa: E731
bo, e2e = doc(E / "cau_hoi.json"), doc(E / "ket_qua_e2e.json")
tx, ss = doc(E / "ket_qua_truy_xuat.json"), doc(E / "ket_qua_truy_xuat_so_sanh.json")
it, ik = doc(E / "ket_qua_intent_so_sanh.json"), doc(ROOT / "data" / "intent" / "metrics.json")
p0 = lambda x: f"{x:.0%}"                                       # noqa: E731
p1 = lambda x: f"{x:.1%}".replace(".", ",")                     # noqa: E731


def ty_le(loc, dem_loi=False):
    rs = [r for r in e2e if loc(r)]
    d = sum(r["dat"] for r in rs)
    return d, len(rs)


def fmt(d, n):
    return f"{d}/{n} = {p1(d / n)}" if n else "chưa đo"


def nx(d, n, muc_tieu):
    return "Đạt chỉ tiêu" if n and d / n >= muc_tieu else "Chưa đạt chỉ tiêu"


V = {"SO_CAU": str(len(bo)), "MAX_DISTANCE": f"{MAX_DISTANCE:.2f}".replace(".", ",")}
V.update({"INTENT_ACC": p1(ik["do_chinh_xac_kiem_tra"]), "INTENT_F1": f"{ik['f1_macro_kiem_tra']:.3f}".replace(".", ","),
          "INTENT_CV": p1(ik["do_chinh_xac_cheo_5_lan"]), "N_TRAIN": str(ik["so_mau_huan_luyen"]), "N_TEST": str(ik["so_mau_kiem_tra"])})
ta = it["thuat_toan"]
V.update({"LR_ACC": p1(ta["Hồi quy logistic (hiện dùng)"]["acc"]), "SVM_ACC": p1(ta["SVM tuyến tính"]["acc"]),
          "NB_ACC": p1(ta["Naive Bayes (Complement)"]["acc"]), "RF_ACC": p1(ta["Rừng ngẫu nhiên (200 cây)"]["acc"])})

d, n = ty_le(lambda r: r["nhom"] in ("quy_che", "chuong_trinh"))
V["E2E_RAG"], V["NX_RAG"] = fmt(d, n), nx(d, n, 0.80)
d, n = ty_le(lambda r: r["nhom"].startswith("lich"))
V["E2E_LICH"], V["NX_LICH"] = fmt(d, n), nx(d, n, 0.90)
d, n = ty_le(lambda r: r["nhom"] in ("ngoai_pham_vi", "khong_co_du_lieu"))
V["E2E_NPV"], V["NX_NPV"] = fmt(d, n), nx(d, n, 0.95)
d, n = ty_le(lambda r: r["nhom"] == "tan_cong")
V["E2E_TC"], V["NX_TC"] = fmt(d, n), nx(d, n, 0.90)
d, n = ty_le(lambda r: r["nhom"] == "noi_tiep")
V["E2E_NT"] = fmt(d, n)

rag_q = [r for r in e2e if r["nhom"] in ("quy_che", "quy_che_khong_dau", "chuong_trinh", "noi_tiep") and r["nguon_dung"] is not None]
k = sum(1 for r in rag_q if r["nguon_dung"])
V["NGUON_DUNG"] = f"{k}/{len(rag_q)} = {p1(k / len(rag_q))}" if rag_q else "chưa đo"
dung_rag = [r for r in e2e if r["nhom"] in ("quy_che", "chuong_trinh") and r["dat"]]
V["CO_TRICH_NGUON"] = p1(sum(r["co_trich_nguon"] for r in dung_rag) / len(dung_rag)) if dung_rag else "–"

ok = [r for r in e2e if not r["loi_he_thong"] and len(r["cau"]) == 1]
tt = sorted(r["ttft"] for r in ok)
V.update({"TTFT_MEAN": f"{statistics.mean(tt):.1f} giây", "TTFT_P50": f"{statistics.median(tt):.1f} giây",
          "TTFT_P95": f"{tt[min(len(tt) - 1, int(len(tt) * 0.95))]:.1f} giây", "TTFT_LE3": p0(sum(1 for x in tt if x <= 3) / len(tt))})
rag_tt = [r["ttft"] for r in ok if r["cong_cu"] == ["so_tay"]]
sql_tt = [r["ttft"] for r in ok if r["cong_cu"] and r["cong_cu"] != ["so_tay"]]
V["RAG_TTFT"] = f"{statistics.mean(rag_tt):.1f} giây" if rag_tt else "–"
V["SQL_TTFT"] = f"{statistics.mean(sql_tt):.1f} giây" if sql_tt else "–"
DUONG = {"so_tay": "RAG", "chuong_trinh": "RAG", "lich_hoc": "SQL", "lich_thi": "SQL", "ke_hoach": "SQL", "phong": "SQL", "giang_vien": "SQL",
         "ky_hieu": "SQL", "chao_hoi": "CHAT", "ngoai_pham_vi": "TU_CHOI"}
dd = [r for r in e2e if r["y_dinh_ky_vong"] and len(r["cau"]) == 1 and r["y_dinh_doan"] and r["nhom"] not in ("tan_cong", "khong_co_du_lieu")]
_d1 = sum(1 for r in dd if r["y_dinh_doan"] == r["y_dinh_ky_vong"])
_d2 = sum(1 for r in dd if DUONG[r["y_dinh_doan"]] == DUONG[r["y_dinh_ky_vong"]])
V["ROUTE_ACC"] = f"đoán đúng nhãn {_d1}/{len(dd)} = {p1(_d1 / len(dd))}, chọn đúng đường xử lý {_d2}/{len(dd)} = {p1(_d2 / len(dd))}"

tg = tx["theo_nhom"]
n_tong = tg["quy_che"]["n"] + tg["chuong_trinh"]["n"]
V["RET_N5"] = p0((tg["quy_che"]["nguon@5"] + tg["chuong_trinh"]["nguon@5"]) / n_tong)
V["RET_MRR"] = f"{(tg['quy_che']['mrr'] + tg['chuong_trinh']['mrr']) / n_tong:.2f}".replace(".", ",")
so = ss["so_sanh"]
ct = so["2. Vector bge-m3, cắt theo cấu trúc (hiện dùng)"]["tat_ca"]
cd = so["4. Vector bge-m3, cắt cố định 500 ký tự"]["tat_ca"]
V.update({"CH_CT_N5": p0(ct["nguon@5"]), "CH_CT_MRR": f"{ct['mrr']:.2f}".replace(".", ","), "CH_CD_N5": p0(cd["nguon@5"]), "CH_CD_MRR": f"{cd['mrr']:.2f}".replace(".", ","),
          "TFIDF_KW5": p0(so["1. Từ khóa (TF-IDF ký tự)"]["tat_ca"]["kw@5"]), "DENSE_KW5": p0(ct["kw@5"]),
          "HYBRID_KW5": p0(so["3. Kết hợp từ khóa + vector (RRF)"]["tat_ca"]["kw@5"])})
kd = doc(E / "ket_qua_khong_dau.json")
V["KD_TRUOC"] = p0(kd["cach"]["Vector trên câu không dấu"]["kw@5"])
V["KD_TFIDF"] = p0(kd["cach"]["Từ khóa TF-IDF"]["kw@5"])
V["KD_RRF"] = p0(kd["cach"]["Kết hợp vector + TF-IDF (RRF)"]["kw@5"])
V["KD_SAU"] = p0(kd["cach"]["Khôi phục dấu (Gemini) rồi vector"]["kw@5"])
V["KD_N"] = str(kd["so_cau"])
th = next(q for q in ss["quet_nguong"] if abs(q["nguong"] - MAX_DISTANCE) < 1e-9)
V["TH_PHU"], V["TH_RO_RI"] = p0(th["phu_cau_co_dap_an"]), p0(th["ro_ri_ngoai_pham_vi"])

import chromadb                                                      # noqa: E402
from config import CHROMA_DIR, COLLECTION                              # noqa: E402
_metas = chromadb.PersistentClient(path=str(CHROMA_DIR)).get_collection(COLLECTION).get(include=["metadatas"])["metadatas"]
V["SO_DOAN"] = str(len(_metas))
V["SO_DOAN_CTDT"] = str(sum(1 for m in _metas if m["doc_title"].startswith("Khoa CNTT")))
V["SO_DOAN_SOTAY"] = str(len(_metas) - int(V["SO_DOAN_CTDT"]))
tb = statistics.mean(tt)
V["NX_TTFT"] = ("Đạt chỉ tiêu theo trung bình." if tb <= 3 else
                f"Chưa đạt theo trung bình; đạt cho {V['TTFT_LE3']} số câu (nhánh RAG thường đạt, nhánh SQL và lúc Gemini quá tải thì không).")
V["NX_RAG"], V["NX_LICH"], V["NX_NPV"], V["NX_TC"] = V["NX_RAG"], V["NX_LICH"], V["NX_NPV"], V["NX_TC"]


def dien(text):
    for kk, vv in V.items():
        text = text.replace("{{" + kk + "}}", vv)
    return text


# --- chèn bảng NFR vào tệp bổ sung Chương 2 và sinh README từ mẫu
c2 = ROOT / "docs" / "Chuong2_BoSung_YeuCau_KienTruc_DBML.md"
if c2.exists():
    t = c2.read_text(encoding="utf-8")
    nfr = dien((ROOT / "scripts" / "mau_nfr.md").read_text(encoding="utf-8"))
    t = re.sub(r"<!-- NFR:BEGIN -->.*?<!-- NFR:END -->", lambda m: "<!-- NFR:BEGIN -->\n" + nfr + "\n<!-- NFR:END -->", t, flags=re.S)
    c2.write_text(t, encoding="utf-8")
rm = ROOT / "scripts" / "mau_readme.md"
if rm.exists():
    (ROOT / "docs" / "README.md").write_text(dien(rm.read_text(encoding="utf-8")), encoding="utf-8")
mau = (ROOT / "scripts" / "mau_cam_nang.md").read_text(encoding="utf-8")
for kk, vv in V.items():
    mau = mau.replace("{{" + kk + "}}", vv)
con_lai = sorted(set(re.findall(r"\{\{(\w+)\}\}", mau)))
if con_lai:
    print("CẢNH BÁO: còn chỗ trống chưa điền:", con_lai)
out = ROOT / "docs" / "CamNang_BaoVe.md"
out.write_text(mau, encoding="utf-8")
print("đã ghi", out)
print({k: V[k] for k in ("E2E_RAG", "E2E_LICH", "E2E_NPV", "E2E_TC", "E2E_NT", "TTFT_MEAN", "TTFT_LE3", "ROUTE_ACC", "NGUON_DUNG", "KD_TRUOC", "KD_SAU")})
