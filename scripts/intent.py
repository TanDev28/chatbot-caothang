"""BỘ PHÂN LOẠI Ý ĐỊNH (intent classifier) - phần HUẤN LUYỆN MÔ HÌNH thật của đồ án.

Bài toán: cho một câu hỏi của sinh viên, đoán xem sinh viên muốn gì (hỏi quy chế? tra lịch học? hỏi phòng? ...).
Hệ thống dùng kết quả này để chọn đường xử lý: quy chế -> RAG (tra Sổ tay), lịch/phòng/giảng viên -> công cụ SQL,
ngoài phạm vi -> từ chối ngay (không tốn lượt gọi Gemini).

Cách làm (học máy cổ điển, nhẹ, chạy được trên laptop):
  1. Chuẩn hóa câu: chữ thường, bỏ dấu tiếng Việt (để gõ không dấu / thiếu dấu vẫn nhận ra).
  2. Biến câu thành vector bằng TF-IDF trên ký tự (2-5 ký tự) và trên từ (1-2 từ).
  3. Hồi quy logistic (Logistic Regression) học cách ánh xạ vector -> nhãn ý định, cho ra XÁC SUẤT từng nhãn.
Đánh giá: huấn luyện trên data/intent/train.csv, đo trên data/intent/test.csv (tập viết tay riêng, mô hình chưa từng thấy).

Chạy huấn luyện:  python scripts/intent.py        (in kết quả, lưu data/intent/model.joblib và metrics.json)
"""
import csv
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import FeatureUnion, Pipeline

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "data" / "intent"
MODEL = DIR / "model.joblib"
METRICS = DIR / "metrics.json"

NHAN_VN = {
    "so_tay": "Hỏi quy chế (Sổ tay)", "chuong_trinh": "Chương trình đào tạo CNTT", "lich_hoc": "Lịch học", "lich_thi": "Lịch thi", "ke_hoach": "Kế hoạch đào tạo",
    "phong": "Phòng học", "giang_vien": "Giảng viên", "ky_hieu": "Ký hiệu, viết tắt", "chao_hoi": "Chào hỏi",
    "ngoai_pham_vi": "Ngoài phạm vi",
}


def chuan_hoa(s: str) -> str:
    s = (s or "").lower().replace("đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip()


def doc_csv(path: Path):
    with open(path, encoding="utf-8", newline="") as f:
        r = list(csv.DictReader(f))
    return [x["text"] for x in r], [x["label"] for x in r]


def tao_mo_hinh() -> Pipeline:
    return Pipeline([
        ("tfidf", FeatureUnion([
            ("ky_tu", TfidfVectorizer(preprocessor=chuan_hoa, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
            ("tu", TfidfVectorizer(preprocessor=chuan_hoa, analyzer="word", ngram_range=(1, 2), sublinear_tf=True,
                                   token_pattern=r"[^\s]+")),
        ])),
        ("lr", LogisticRegression(C=20, max_iter=3000, class_weight="balanced")),
    ])


def huan_luyen() -> dict:
    X_tr, y_tr = doc_csv(DIR / "train.csv")
    X_te, y_te = doc_csv(DIR / "test.csv")
    nhan = sorted(set(y_tr))

    # kiểm tra chéo 5 lần trên tập huấn luyện (chỉ để tham khảo; câu sinh từ mẫu nên dễ giống nhau)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    dp = cross_val_predict(tao_mo_hinh(), X_tr, y_tr, cv=cv)
    cv_acc = float(accuracy_score(y_tr, dp))

    mh = tao_mo_hinh().fit(X_tr, y_tr)
    pred = mh.predict(X_te)
    prob = mh.predict_proba(X_te)
    rep = classification_report(y_te, pred, labels=nhan, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_te, pred, labels=nhan)

    # ngưỡng tin cậy: đo độ chính xác khi chỉ nhận dự đoán có xác suất >= ngưỡng
    do_tin_cay = {}
    for nguong in (0.4, 0.5, 0.6, 0.7, 0.8):
        chon = prob.max(axis=1) >= nguong
        do_tin_cay[str(nguong)] = {
            "ty_le_nhan_duoc": float(chon.mean()),
            "do_chinh_xac": float((np.array(pred)[chon] == np.array(y_te)[chon]).mean()) if chon.any() else None}

    sai = [{"cau": t, "that": a, "doan": b, "xac_suat": round(float(p.max()), 2)}
           for t, a, b, p in zip(X_te, y_te, pred, prob) if a != b]
    ket_qua = {
        "huan_luyen_luc": datetime.now().strftime("%Y-%m-%d %H:%M"), "thuat_toan": "TF-IDF (ký tự 2-5 + từ 1-2) + Logistic Regression",
        "so_mau_huan_luyen": len(X_tr), "so_mau_kiem_tra": len(X_te), "cac_nhan": nhan,
        "do_chinh_xac_kiem_tra": float(accuracy_score(y_te, pred)), "f1_macro_kiem_tra": float(f1_score(y_te, pred, average="macro")),
        "do_chinh_xac_cheo_5_lan": cv_acc,
        "theo_nhan": {k: {"precision": round(rep[k]["precision"], 3), "recall": round(rep[k]["recall"], 3),
                          "f1": round(rep[k]["f1-score"], 3), "so_mau": int(rep[k]["support"])} for k in nhan},
        "ma_tran_nham_lan": cm.tolist(), "theo_nguong_tin_cay": do_tin_cay, "cau_doan_sai": sai,
    }
    DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(mh, MODEL)
    METRICS.write_text(json.dumps(ket_qua, ensure_ascii=False, indent=2), encoding="utf-8")
    global _mh, _mtime
    _mh, _mtime = None, 0                         # lần dự đoán sau nạp lại mô hình mới
    return ket_qua


# ---------------------------------------------------------------- dùng mô hình
_mh = None
_mtime = 0.0


def _nap():
    global _mh, _mtime
    if not MODEL.exists():
        return None
    m = MODEL.stat().st_mtime
    if _mh is None or m != _mtime:
        try:
            _mh, _mtime = joblib.load(MODEL), m
        except Exception as e:                                   # file hỏng/không khớp phiên bản -> dùng quy tắc cũ
            print("Không nạp được mô hình ý định:", repr(e))
            _mh, _mtime = None, m
    return _mh


def du_doan(cau: str, top: int = 3):
    """Trả về (nhãn, xác suất, danh sách top) hoặc None nếu chưa có mô hình."""
    mh = _nap()
    if mh is None or not (cau or "").strip():
        return None
    p = mh.predict_proba([cau])[0]
    cls = mh.classes_
    thu_tu = np.argsort(-p)[:top]
    xep = [{"nhan": str(cls[i]), "ten": NHAN_VN.get(str(cls[i]), str(cls[i])), "xac_suat": round(float(p[i]), 3)} for i in thu_tu]
    return xep[0]["nhan"], xep[0]["xac_suat"], xep


def doc_ket_qua() -> dict | None:
    try:
        return json.loads(METRICS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


if __name__ == "__main__":
    # Gọi qua module "intent" (không phải __main__) để mô hình lưu ra tham chiếu đúng tới hàm chuan_hoa khi nạp lại ở nơi khác
    import intent as _m
    kq = _m.huan_luyen()
    print(f"Huấn luyện xong: {kq['so_mau_huan_luyen']} mẫu huấn luyện, {kq['so_mau_kiem_tra']} mẫu kiểm tra")
    print(f"Độ chính xác trên tập kiểm tra (viết tay, chưa thấy): {kq['do_chinh_xac_kiem_tra']:.1%}   F1 macro: {kq['f1_macro_kiem_tra']:.3f}")
    print(f"Độ chính xác kiểm tra chéo 5 lần trên tập huấn luyện: {kq['do_chinh_xac_cheo_5_lan']:.1%}")
    print(f"\n{'nhãn':<15}{'precision':>10}{'recall':>8}{'f1':>7}{'số mẫu':>8}")
    for k, v in kq["theo_nhan"].items():
        print(f"{k:<15}{v['precision']:>10}{v['recall']:>8}{v['f1']:>7}{v['so_mau']:>8}")
    print("\nTheo ngưỡng tin cậy:")
    for n, v in kq["theo_nguong_tin_cay"].items():
        print(f"  >= {n}: nhận được {v['ty_le_nhan_duoc']:.0%} câu, đúng {v['do_chinh_xac']:.1%}" if v["do_chinh_xac"] is not None else f"  >= {n}: không có")
    print(f"\nCác câu đoán sai ({len(kq['cau_doan_sai'])}):")
    for s in kq["cau_doan_sai"]:
        print(f"  [{s['that']} -> {s['doan']} ({s['xac_suat']})] {s['cau']}")
