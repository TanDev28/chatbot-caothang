"""ĐÁNH GIÁ CÁCH XỬ LÝ CÂU HỎI TIẾNG VIỆT KHÔNG DẤU -> data/eval/ket_qua_khong_dau.json

Vấn đề: mô hình vector bge-m3 tìm kém khi sinh viên gõ không dấu. So sánh 5 cách trên các câu quy chế và chương trình đào tạo
được tự động BỎ DẤU (đáp án chuẩn giữ nguyên):
  1. Vector bge-m3 trên câu không dấu
  2. Từ khóa TF-IDF ký tự (đã bỏ dấu)
  3. Kết hợp 1 + 2 bằng RRF
  4. Khôi phục dấu bằng Gemini rồi tìm bằng vector       (thêm 1 lượt gọi mô hình, chỉ với câu không dấu)
  5. Khôi phục dấu bằng Gemini rồi kết hợp vector + TF-IDF
  Đối chứng: vector trên câu CÓ dấu (câu gốc).
Chạy:  python scripts/danh_gia_khong_dau.py
"""
import json
import sys
import time
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import buoc6_hoi_dap as rag                                   # noqa: E402
from danh_gia import cham_tu_khoa                             # noqa: E402

DIR = ROOT / "data" / "eval"
CACHE = DIR / "khoi_phuc_dau_cache.json"


def khoi_phuc_dau(cau_khong_dau: str) -> str:
    from google.genai import types
    from config import GEMINI_MODEL
    r = rag._llm.models.generate_content(
        model=GEMINI_MODEL, contents="Thêm dấu tiếng Việt đầy đủ và đúng cho câu hỏi sau. Chỉ trả về đúng một câu đã thêm dấu, không giải thích, "
                                     "không thêm hay bớt từ.\nCâu: " + cau_khong_dau,
        config=types.GenerateContentConfig(temperature=0.0, thinking_config=types.ThinkingConfig(thinking_level="MINIMAL")))
    return (r.text or "").strip().strip('"')


def xh(diem):
    return list(np.argsort(-diem))


def rrf(*ds, k=60):
    t = {}
    for d in ds:
        for r, i in enumerate(d):
            t[i] = t.get(i, 0) + 1 / (k + r + 1)
    return [i for i, _ in sorted(t.items(), key=lambda x: -x[1])]


def main():
    rag._khoi_tao()
    du = rag._col.get(include=["documents", "metadatas", "embeddings"])
    tai_lieu, tieu_de = list(du["documents"]), [m["doc_title"] for m in du["metadatas"]]
    emb = np.array(du["embeddings"], dtype=np.float32)
    ds = [c for c in json.load(open(DIR / "cau_hoi.json", encoding="utf-8"))
          if c["cham"] == "tu_khoa" and c["nguon"] and c["nhom"] in ("quy_che", "chuong_trinh")]
    goc = [c["luot"][-1] for c in ds]
    kd = [rag.bo_dau(q) for q in goc]
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    khoi_phuc = []
    for q in kd:
        if q not in cache:
            try:
                cache[q] = khoi_phuc_dau(q)
            except Exception as e:
                print("lỗi khôi phục dấu:", repr(e)[:80])
                cache[q] = q
            CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
            time.sleep(3)
        khoi_phuc.append(cache[q])
    giong = np.mean([SequenceMatcher(None, a.lower(), b.lower()).ratio() for a, b in zip(goc, khoi_phuc)])
    dung_het = np.mean([a.lower().strip(" ?.") == b.lower().strip(" ?.") for a, b in zip(goc, khoi_phuc)])
    print(f"Khôi phục dấu: giống câu gốc trung bình {giong:.1%}, khớp hoàn toàn {dung_het:.0%}")

    tf = TfidfVectorizer(preprocessor=rag.bo_dau, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)
    X = tf.fit_transform(tai_lieu)
    e = lambda qs: rag._embedder.encode(qs, normalize_embeddings=True)       # noqa: E731
    d_kd, d_kp, d_goc = e(kd) @ emb.T, e(khoi_phuc) @ emb.T, e(goc) @ emb.T
    t_kd = linear_kernel(tf.transform(kd), X)
    cach = {
        "Vector trên câu không dấu": [xh(d_kd[i])[:5] for i in range(len(ds))],
        "Từ khóa TF-IDF": [xh(t_kd[i])[:5] for i in range(len(ds))],
        "Kết hợp vector + TF-IDF (RRF)": [rrf(xh(d_kd[i]), xh(t_kd[i]))[:5] for i in range(len(ds))],
        "Khôi phục dấu (Gemini) rồi vector": [xh(d_kp[i])[:5] for i in range(len(ds))],
        "Khôi phục dấu (Gemini) rồi vector + TF-IDF": [rrf(xh(d_kp[i]), xh(t_kd[i]))[:5] for i in range(len(ds))],
        "Đối chứng: vector trên câu CÓ dấu": [xh(d_goc[i])[:5] for i in range(len(ds))],
    }
    kq = {"so_cau": len(ds), "do_giong_khoi_phuc": float(giong), "khop_hoan_toan": float(dung_het), "cach": {}}
    print(f"\n{len(ds)} câu không dấu tự sinh:")
    print(f"{'cách':<46}{'nguồn@1':>9}{'nguồn@5':>9}{'từ khóa@5':>11}{'MRR':>7}")
    for ten, tops in cach.items():
        h1 = h5 = kw = 0
        mrr = 0.0
        for c, top in zip(ds, tops):
            hang = next((r for r, i in enumerate(top, 1) if c["nguon"].lower() in tieu_de[i].lower()), None)
            h1 += hang == 1 if hang else 0
            h5 += 1 if hang else 0
            mrr += 1 / hang if hang else 0
            kw += 1 if cham_tu_khoa(" ".join(tai_lieu[i] for i in top), c["kw"]) else 0
        n = len(ds)
        kq["cach"][ten] = {"nguon@1": h1 / n, "nguon@5": h5 / n, "kw@5": kw / n, "mrr": mrr / n}
        print(f"{ten:<46}{h1 / n:>9.0%}{h5 / n:>9.0%}{kw / n:>11.0%}{mrr / n:>7.2f}")
    (DIR / "ket_qua_khong_dau.json").write_text(json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
