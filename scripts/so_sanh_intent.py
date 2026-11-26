"""SO SÁNH CÁC MÔ HÌNH PHÂN LOẠI Ý ĐỊNH và đường cong học (learning curve) -> data/eval/ket_qua_intent_so_sanh.json

Mục đích: biện minh vì sao chọn TF-IDF + hồi quy logistic, và cho thấy mô hình học được từ dữ liệu.
  A. So sánh thuật toán (cùng đặc trưng):  hồi quy logistic, SVM tuyến tính, Naive Bayes, rừng ngẫu nhiên
  B. So sánh đặc trưng (cùng thuật toán):  n-gram ký tự + từ (hiện dùng), chỉ ký tự, chỉ từ, không bỏ dấu
  C. Baseline quy tắc từ khóa cũ (chỉ phân biệt được "đi RAG hay không") và baseline đoán lớp phổ biến nhất
  D. Đường cong học: độ chính xác theo tỉ lệ dữ liệu huấn luyện (10% ... 100%)
Chạy:  python scripts/so_sanh_intent.py
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import intent                                    # noqa: E402

X_tr, y_tr = intent.doc_csv(intent.DIR / "train.csv")
X_te, y_te = intent.doc_csv(intent.DIR / "test.csv")


def dac_trung(kieu="ca_hai", bo_dau=True):
    pre = intent.chuan_hoa if bo_dau else (lambda s: re.sub(r"\s+", " ", (s or "").lower()).strip())
    ky_tu = TfidfVectorizer(preprocessor=pre, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)
    tu = TfidfVectorizer(preprocessor=pre, analyzer="word", ngram_range=(1, 2), sublinear_tf=True, token_pattern=r"[^\s]+")
    if kieu == "ky_tu":
        return ky_tu
    if kieu == "tu":
        return tu
    return FeatureUnion([("ky_tu", ky_tu), ("tu", tu)])


def danh_gia(mh, x=X_tr, y=y_tr):
    mh.fit(x, y)
    p = mh.predict(X_te)
    return {"acc": float(accuracy_score(y_te, p)), "f1": float(f1_score(y_te, p, average="macro"))}


def main():
    kq = {"thuat_toan": {}, "dac_trung": {}, "baseline": {}, "duong_cong_hoc": []}
    thuat_toan = {
        "Hồi quy logistic (hiện dùng)": LogisticRegression(C=20, max_iter=3000, class_weight="balanced"),
        "SVM tuyến tính": LinearSVC(C=1.0, class_weight="balanced"),
        "Naive Bayes (Complement)": ComplementNB(alpha=0.3),
        "Rừng ngẫu nhiên (200 cây)": RandomForestClassifier(n_estimators=200, random_state=0, class_weight="balanced"),
    }
    for ten, mh in thuat_toan.items():
        kq["thuat_toan"][ten] = danh_gia(Pipeline([("tfidf", dac_trung()), ("mh", mh)]))
    cau_hinh_dt = {"Ký tự 2-5 + từ 1-2 (hiện dùng)": ("ca_hai", True), "Chỉ n-gram ký tự": ("ky_tu", True),
                   "Chỉ n-gram từ": ("tu", True), "Ký tự + từ, KHÔNG bỏ dấu": ("ca_hai", False)}
    for ten, (kieu, bd) in cau_hinh_dt.items():
        kq["dac_trung"][ten] = danh_gia(Pipeline([("tfidf", dac_trung(kieu, bd)),
                                                 ("mh", LogisticRegression(C=20, max_iter=3000, class_weight="balanced"))]))
    # baseline quy tắc cũ: chỉ biết đi RAG hay không
    import chatbot
    rag_that = [l in ("so_tay", "chuong_trinh") for l in y_te]
    rag_doan = [bool(chatbot.MAU_GIO_TIET.search(c)) or not (chatbot.MAU_LICH.search(c) or chatbot.MAU_VIET_TAT.search(c)) for c in X_te]
    mh = Pipeline([("tfidf", dac_trung()), ("mh", LogisticRegression(C=20, max_iter=3000, class_weight="balanced"))]).fit(X_tr, y_tr)
    rag_mh = [l in ("so_tay", "chuong_trinh") for l in mh.predict(X_te)]
    pho_bien = max(set(y_tr), key=y_tr.count)
    kq["baseline"] = {
        "Quy tắc từ khóa cũ (chỉ phân biệt RAG / không RAG)": {"acc_nhi_phan": float(np.mean([a == b for a, b in zip(rag_that, rag_doan)]))},
        "Mô hình hiện dùng, cùng bài toán nhị phân RAG / không RAG": {"acc_nhi_phan": float(np.mean([a == b for a, b in zip(rag_that, rag_mh)]))},
        f"Luôn đoán lớp phổ biến nhất ({pho_bien})": {"acc": float(np.mean([l == pho_bien for l in y_te]))},
        "Đoán ngẫu nhiên đều 10 lớp": {"acc": 0.1},
    }
    # đường cong học
    rnd = np.random.RandomState(0)
    n = len(X_tr)
    for ty_le in (0.1, 0.2, 0.3, 0.5, 0.75, 1.0):
        accs = []
        for lan in range(5 if ty_le < 1 else 1):
            idx = rnd.choice(n, int(n * ty_le), replace=False)
            try:
                r = danh_gia(Pipeline([("tfidf", dac_trung()), ("mh", LogisticRegression(C=20, max_iter=3000, class_weight="balanced"))]),
                             [X_tr[i] for i in idx], [y_tr[i] for i in idx])
                accs.append(r["acc"])
            except ValueError:
                pass
        kq["duong_cong_hoc"].append({"ty_le": ty_le, "so_mau": int(n * ty_le), "acc_tb": float(np.mean(accs)), "acc_do_lech": float(np.std(accs))})

    print("A. Thuật toán:")
    for k, v in kq["thuat_toan"].items():
        print(f"  {k:<34} acc={v['acc']:.1%}  F1 macro={v['f1']:.3f}")
    print("B. Đặc trưng:")
    for k, v in kq["dac_trung"].items():
        print(f"  {k:<34} acc={v['acc']:.1%}  F1 macro={v['f1']:.3f}")
    print("C. Baseline:")
    for k, v in kq["baseline"].items():
        print(f"  {k:<62} {list(v.values())[0]:.1%}")
    print("D. Đường cong học:")
    for r in kq["duong_cong_hoc"]:
        print(f"  {r['ty_le']:>5.0%} ({r['so_mau']:>3} mẫu): acc={r['acc_tb']:.1%} ± {r['acc_do_lech']:.1%}")
    (ROOT / "data" / "eval" / "ket_qua_intent_so_sanh.json").write_text(json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
