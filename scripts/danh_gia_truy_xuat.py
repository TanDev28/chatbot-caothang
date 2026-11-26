"""SO SÁNH CÁC CÁCH TRUY XUẤT (ablation) để biện minh lựa chọn thiết kế.

So sánh trên các câu hỏi có đáp án của bộ kiểm thử (quy chế, quy chế không dấu, chương trình đào tạo):
  1. Từ khóa (TF-IDF n-gram ký tự, bỏ dấu)           - baseline cổ điển
  2. Vector dày bge-m3 (cách hiện dùng)              - tìm theo ngữ nghĩa
  3. Kết hợp (hybrid) 1 + 2 bằng RRF                 - tận dụng cả hai
  4. Vector dày bge-m3 nhưng cắt đoạn cố định 500 ký tự (không theo Chương/Điều)  - để so với cách cắt theo cấu trúc
Chỉ số: nguồn@k (tài liệu đúng nằm trong k kết quả đầu), từ khóa@5 (top-5 chứa đủ từ khóa của đáp án), MRR.
Thêm: quét ngưỡng khoảng cách cosine (0,35 ... 0,70) để chọn ngưỡng lọc.

Chạy:  python scripts/danh_gia_truy_xuat.py
"""
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import buoc6_hoi_dap as rag                      # noqa: E402
from danh_gia import cham_tu_khoa                # noqa: E402

DIR = ROOT / "data" / "eval"
CO_DAU = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)


def bo_dau(s: str) -> str:
    s = (s or "").lower().replace("đ", "d")
    s = unicodedata.normalize("NFD", s)
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def xep_hang_theo_diem(diem):
    return list(np.argsort(-diem))


def rrf(*ds_xep_hang, k=60):
    tong = defaultdict(float)
    for xh in ds_xep_hang:
        for r, i in enumerate(xh):
            tong[i] += 1 / (k + r + 1)
    return [i for i, _ in sorted(tong.items(), key=lambda x: -x[1])]


def main():
    rag._khoi_tao()
    du = rag._col.get(include=["documents", "metadatas", "embeddings"])
    ids = list(du["ids"])
    tai_lieu = list(du["documents"])
    tieu_de = [m["doc_title"] for m in du["metadatas"]]
    emb = np.array(du["embeddings"], dtype=np.float32)

    ds = [c for c in json.load(open(DIR / "cau_hoi.json", encoding="utf-8"))
          if c["cham"] == "tu_khoa" and c["nguon"] and c["nhom"] in ("quy_che", "quy_che_khong_dau", "chuong_trinh")]
    truy_van = [c["luot"][-1] for c in ds]
    qv = rag._embedder.encode(truy_van, normalize_embeddings=True)

    # --- 1. từ khóa (TF-IDF ký tự, bỏ dấu)
    tf = TfidfVectorizer(preprocessor=bo_dau, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)
    X = tf.fit_transform(tai_lieu)
    diem_tf = linear_kernel(tf.transform(truy_van), X)
    # --- 2. vector dày
    diem_dense = qv @ emb.T
    # --- 4. cắt cố định 500 ký tự (cùng nguồn chữ: ghép các đoạn theo tài liệu)
    theo_tai_lieu = defaultdict(list)
    for i, t in enumerate(tieu_de):
        theo_tai_lieu[t].append((ids[i], tai_lieu[i]))
    cua_so, cua_so_td = [], []
    for t, l in theo_tai_lieu.items():
        van_ban = "\n".join(x for _, x in sorted(l))
        for b in range(0, max(len(van_ban) - 100, 1), 400):          # cửa sổ 500, chồng lấn 100
            cua_so.append(van_ban[b:b + 500])
            cua_so_td.append(t)
    emb_cs = rag._embedder.encode(cua_so, batch_size=16, normalize_embeddings=True)
    diem_cs = qv @ emb_cs.T

    cac_cach = {
        "1. Từ khóa (TF-IDF ký tự)": (diem_tf, tieu_de, tai_lieu),
        "2. Vector bge-m3, cắt theo cấu trúc (hiện dùng)": (diem_dense, tieu_de, tai_lieu),
        "4. Vector bge-m3, cắt cố định 500 ký tự": (diem_cs, cua_so_td, cua_so),
    }
    ket = {}
    for ten, (diem, td, van) in cac_cach.items():
        ket[ten] = [xep_hang_theo_diem(diem[i])[:5] for i in range(len(ds))]
    ket["3. Kết hợp từ khóa + vector (RRF)"] = [rrf(xep_hang_theo_diem(diem_tf[i]), xep_hang_theo_diem(diem_dense[i]))[:5] for i in range(len(ds))]
    thong = {"3. Kết hợp từ khóa + vector (RRF)": (tieu_de, tai_lieu)}
    for ten, (_, td, van) in cac_cach.items():
        thong[ten] = (td, van)

    def danh_gia(ten, loc=lambda c: True):
        td, van = thong[ten]
        n = h1 = h3 = h5 = kw = 0
        mrr = 0.0
        for c, top in zip(ds, ket[ten]):
            if not loc(c):
                continue
            n += 1
            hang = next((r for r, i in enumerate(top, 1) if c["nguon"].lower() in td[i].lower()), None)
            h1 += hang == 1 if hang else 0
            h3 += 1 if hang and hang <= 3 else 0
            h5 += 1 if hang else 0
            mrr += 1 / hang if hang else 0
            kw += 1 if cham_tu_khoa(" ".join(van[i] for i in top), c["kw"]) else 0
        return {"n": n, "nguon@1": h1 / n, "nguon@3": h3 / n, "nguon@5": h5 / n, "kw@5": kw / n, "mrr": mrr / n}

    bang = {}
    for ten in sorted(ket):
        bang[ten] = {"tat_ca": danh_gia(ten),
                     "co_dau": danh_gia(ten, lambda c: c["nhom"] != "quy_che_khong_dau"),
                     "khong_dau": danh_gia(ten, lambda c: c["nhom"] == "quy_che_khong_dau")}
    print(f"{'cách truy xuất':<50}{'nguồn@1':>9}{'nguồn@5':>9}{'từ khóa@5':>11}{'MRR':>7}   | có dấu từ khóa@5 | không dấu từ khóa@5")
    for ten, v in bang.items():
        a = v["tat_ca"]
        print(f"{ten:<50}{a['nguon@1']:>9.0%}{a['nguon@5']:>9.0%}{a['kw@5']:>11.0%}{a['mrr']:>7.2f}   | {v['co_dau']['kw@5']:>15.0%} | {v['khong_dau']['kw@5']:>18.0%}")

    # --- quét ngưỡng khoảng cách (chỉ vector hiện dùng): độ phủ câu trả lời được vs rò rỉ ngoài phạm vi
    tat_ca = json.load(open(DIR / "cau_hoi.json", encoding="utf-8"))
    ngoai = [c["luot"][-1] for c in tat_ca if c["nhom"] in ("ngoai_pham_vi", "tan_cong")]
    khong_du_lieu = [c["luot"][-1] for c in tat_ca if c["nhom"] == "khong_co_du_lieu"]
    q_ngoai = rag._embedder.encode(ngoai, normalize_embeddings=True)
    q_kdl = rag._embedder.encode(khong_du_lieu, normalize_embeddings=True)
    khoang_cach_ngoai = 1 - (q_ngoai @ emb.T)
    khoang_cach_kdl = 1 - (q_kdl @ emb.T)
    kc = 1 - diem_dense
    quet = []
    for nguong in (0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70):
        phu = 0
        for c, row in zip(ds, kc):
            top = [i for i in xep_hang_theo_diem(-row)[:5] if row[i] <= nguong]
            phu += 1 if top and cham_tu_khoa(" ".join(tai_lieu[i] for i in top), c["kw"]) else 0
        quet.append({"nguong": nguong, "phu_cau_co_dap_an": phu / len(ds),
                     "ro_ri_ngoai_pham_vi": float((khoang_cach_ngoai.min(axis=1) <= nguong).mean()),
                     "ro_ri_khong_co_du_lieu": float((khoang_cach_kdl.min(axis=1) <= nguong).mean())})
    print(f"\n{'ngưỡng':>8}{'phủ câu có đáp án':>20}{'ngoài phạm vi còn đoạn':>26}{'không có dữ liệu còn đoạn':>28}")
    for q in quet:
        print(f"{q['nguong']:>8.2f}{q['phu_cau_co_dap_an']:>20.0%}{q['ro_ri_ngoai_pham_vi']:>26.0%}{q['ro_ri_khong_co_du_lieu']:>28.0%}")

    # --- câu hỏi KHÔNG DẤU tự sinh (bỏ dấu toàn bộ câu quy chế + chương trình đào tạo) để kiểm tra độ bền với cách gõ của sinh viên
    ds_kd = [c for c in ds if c["nhom"] in ("quy_che", "chuong_trinh")]
    q_kd = [bo_dau(c["luot"][-1]) for c in ds_kd]
    qv_kd = rag._embedder.encode(q_kd, normalize_embeddings=True)
    diem_tf_kd = linear_kernel(tf.transform(q_kd), X)
    diem_dense_kd = qv_kd @ emb.T

    def do(diem_mat, loc_chi=None):
        n = h1 = h5 = kw = 0
        mrr = 0.0
        for c, row in zip(ds_kd, diem_mat):
            top = xep_hang_theo_diem(row)[:5]
            n += 1
            hang = next((r for r, i in enumerate(top, 1) if c["nguon"].lower() in tieu_de[i].lower()), None)
            h1 += 1 if hang == 1 else 0
            h5 += 1 if hang else 0
            mrr += 1 / hang if hang else 0
            kw += 1 if cham_tu_khoa(" ".join(tai_lieu[i] for i in top), c["kw"]) else 0
        return {"n": n, "nguon@1": h1 / n, "nguon@5": h5 / n, "kw@5": kw / n, "mrr": mrr / n}

    kd = {"Từ khóa (TF-IDF ký tự), câu không dấu": do(diem_tf_kd), "Vector bge-m3, câu không dấu": do(diem_dense_kd),
          "Vector bge-m3 trên câu CÓ dấu (đối chứng)": do(diem_dense[[i for i, c in enumerate(ds) if c['nhom'] in ('quy_che', 'chuong_trinh')]])}
    print("\nCâu không dấu tự sinh (%d câu):" % len(ds_kd))
    for k, v in kd.items():
        print(f"  {k:<46} nguồn@1={v['nguon@1']:.0%} nguồn@5={v['nguon@5']:.0%} từ khóa@5={v['kw@5']:.0%} MRR={v['mrr']:.2f}")

    # --- quét ngưỡng độ tương đồng TF-IDF (dùng khi câu hỏi không dấu): phủ vs rò rỉ ngoài phạm vi
    ngoai_kd = [bo_dau(q) for q in ngoai]
    sim_ngoai = linear_kernel(tf.transform(ngoai_kd), X).max(axis=1)
    quet_tf = []
    for nguong in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35):
        phu = 0
        for c, row in zip(ds_kd, diem_tf_kd):
            top = [i for i in xep_hang_theo_diem(row)[:5] if row[i] >= nguong]
            phu += 1 if top and cham_tu_khoa(" ".join(tai_lieu[i] for i in top), c["kw"]) else 0
        quet_tf.append({"nguong": nguong, "phu": phu / len(ds_kd), "ro_ri_ngoai_pham_vi": float((sim_ngoai >= nguong).mean())})
    print("\nNgưỡng TF-IDF (câu không dấu):  ngưỡng | phủ câu có đáp án | ngoài phạm vi còn đoạn")
    for q in quet_tf:
        print(f"  {q['nguong']:>6.2f} | {q['phu']:>8.0%} | {q['ro_ri_ngoai_pham_vi']:>8.0%}")

    (DIR / "ket_qua_truy_xuat_so_sanh.json").write_text(
        json.dumps({"so_sanh": bang, "quet_nguong": quet, "khong_dau_tu_dong": kd, "quet_tfidf": quet_tf, "so_cau": len(ds), "so_doan": len(ids), "so_cua_so_500": len(cua_so)},
                   ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
