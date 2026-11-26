"""BƯỚC 6b: RAG hoàn chỉnh = Tìm đoạn liên quan (Retrieval) + Gemini viết câu trả lời (Generation).

Chạy:  python scripts/buoc6_hoi_dap.py "sinh viên nộp học phí bằng cách nào"
Hoặc:  python scripts/buoc6_hoi_dap.py          (hỏi liên tục)
Hàm tra_loi() sẽ được giao diện web (Bước sau) gọi lại.
"""
import os
import re
import sys
import time
import unicodedata

import chromadb
import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from config import (CHROMA_DIR, COLLECTION, EMBED_MODEL, GEMINI_MODEL,
                    GEMINI_FALLBACK_MODELS, MAX_DISTANCE, MIN_TFIDF, ROOT, TOP_K)

load_dotenv(ROOT / ".env")

# "Luật chơi" cho LLM. Đây là phần QUAN TRỌNG NHẤT để chatbot không bịa.
SYSTEM_PROMPT = """Bạn là trợ lý hỗ trợ sinh viên Trường Cao đẳng Kỹ thuật Cao Thắng.
Quy tắc:
1. CHỈ trả lời dựa trên phần "TÀI LIỆU" được cung cấp. Không dùng kiến thức bên ngoài, không đoán.
2. Nếu tài liệu không có thông tin để trả lời, nói rõ: "Mình chưa tìm thấy thông tin này trong sổ tay"
   và gợi ý sinh viên liên hệ Phòng Công tác Chính trị - HSSV.
3. Sau mỗi ý, ghi nguồn bằng số trong ngoặc vuông, ví dụ [1] hoặc [2][3].
4. Trả lời bằng tiếng Việt, ngắn gọn, rõ ràng; có thể dùng gạch đầu dòng.
5. Số liệu, mức tiền, thời gian phải chép đúng như tài liệu."""

# Nạp 1 lần dùng nhiều lần (nạp model mất vài giây, không nên làm mỗi câu hỏi)
_embedder = None
_col = None
_llm = None


def _khoi_tao():
    global _embedder, _col, _llm
    if _embedder is None:
        _embedder = SentenceTransformer(EMBED_MODEL)
        _col = chromadb.PersistentClient(path=str(CHROMA_DIR)).get_collection(COLLECTION)
        _llm = genai.Client(api_key=os.environ["GEMINI_API_KEY"])


# ---------------------------------------------------------------- câu hỏi KHÔNG DẤU -> tìm theo từ khóa
# Đo thực tế: mô hình vector bge-m3 kém với tiếng Việt không dấu (chỉ 56% từ khóa@5 so với 96% khi có dấu). TF-IDF ký tự giúp xếp hạng
# tốt hơn nhưng vẫn thấp; cách tốt nhất là khôi phục dấu bằng Gemini rồi tìm vector (96%). TF-IDF giữ làm phương án dự phòng.
CO_DAU = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.IGNORECASE)
_tf: dict = {"n": -1}


def bo_dau(s: str) -> str:
    s = (s or "").lower().replace("đ", "d")
    s = unicodedata.normalize("NFD", s)
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def _khoi_tao_tu_khoa():
    """Dựng chỉ mục TF-IDF từ các đoạn đang có trong ChromaDB; tự dựng lại khi admin thêm/xóa tài liệu."""
    _khoi_tao()
    n = _col.count()
    if _tf["n"] == n:
        return
    du = _col.get(include=["documents", "metadatas"])
    vec = TfidfVectorizer(preprocessor=bo_dau, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)
    _tf.update(n=n, vec=vec, mat=vec.fit_transform(du["documents"]), docs=du["documents"], metas=du["metadatas"])


def tim_doan_tu_khoa(cau_hoi: str, top_k: int = TOP_K) -> list[dict]:
    _khoi_tao_tu_khoa()
    sim = linear_kernel(_tf["vec"].transform([cau_hoi]), _tf["mat"])[0]
    return [{"text": _tf["docs"][i], "distance": float(1 - sim[i]), **_tf["metas"][i]}
            for i in np.argsort(-sim)[:top_k] if sim[i] >= MIN_TFIDF]


def la_khong_dau(cau_hoi: str) -> bool:
    return len(cau_hoi.strip()) >= 8 and not CO_DAU.search(cau_hoi) and bool(re.search(r"[a-zA-Z]{3}", cau_hoi))


_cache_dau: dict[str, str] = {}


def khoi_phuc_dau(cau_khong_dau: str) -> str:
    """Nhờ Gemini thêm dấu cho câu gõ không dấu (1 lượt gọi ngắn, có nhớ đệm). Lỗi thì để ngoại lệ cho nơi gọi dùng phương án dự phòng."""
    if cau_khong_dau in _cache_dau:
        return _cache_dau[cau_khong_dau]
    from config import THINKING_THEO_MODEL
    muc = THINKING_THEO_MODEL.get(GEMINI_MODEL)
    r = _llm.models.generate_content(
        model=GEMINI_MODEL, contents="Thêm dấu tiếng Việt đầy đủ và đúng cho câu hỏi sau. Chỉ trả về đúng một câu đã thêm dấu, không giải thích, "
                                     "không thêm hay bớt từ.\nCâu: " + cau_khong_dau,
        config=types.GenerateContentConfig(temperature=0.0, thinking_config=types.ThinkingConfig(thinking_level=muc) if muc else None))
    kq = (r.text or "").strip().strip('"')
    if kq:
        if len(_cache_dau) > 500:
            _cache_dau.clear()
        _cache_dau[cau_khong_dau] = kq
    return kq


def _tim_vector(cau_hoi: str) -> list[dict]:
    q = _embedder.encode([cau_hoi], normalize_embeddings=True)
    kq = _col.query(query_embeddings=q.tolist(), n_results=TOP_K)
    doan = []
    for i in range(len(kq["ids"][0])):
        if kq["distances"][0][i] <= MAX_DISTANCE:
            doan.append({"text": kq["documents"][0][i],
                         "distance": kq["distances"][0][i],
                         **kq["metadatas"][0][i]})
    return doan


def tim_doan(cau_hoi: str) -> list[dict]:
    """R: tìm TOP_K đoạn gần nhất, bỏ những đoạn quá xa (không liên quan).
    Câu KHÔNG DẤU: khôi phục dấu bằng Gemini rồi tìm bằng vector (đo được ngang câu có dấu: 96% từ khóa@5, so với 56% nếu tìm thẳng);
    nếu không khôi phục được (lỗi, hết hạn mức) thì dùng TF-IDF làm phương án dự phòng."""
    _khoi_tao()
    if la_khong_dau(cau_hoi):
        try:
            cau_dau = khoi_phuc_dau(cau_hoi)
        except Exception as e:
            print("Không khôi phục được dấu, dùng TF-IDF:", repr(e)[:100])
            cau_dau = ""
        if cau_dau and CO_DAU.search(cau_dau):
            return _tim_vector(cau_dau)
        return tim_doan_tu_khoa(cau_hoi)
    return _tim_vector(cau_hoi)


def tra_loi(cau_hoi: str) -> dict:
    """Trả về {'answer': chuỗi trả lời, 'sources': [các đoạn đã dùng]}."""
    doan = tim_doan(cau_hoi)
    if not doan:                    # không có đoạn nào đủ gần -> khỏi gọi LLM (đỡ tốn, đỡ bịa)
        return {"answer": "Mình chưa tìm thấy thông tin này trong sổ tay. "
                          "Bạn vui lòng liên hệ Phòng Công tác Chính trị - HSSV nhé.",
                "sources": []}

    # Ghép các đoạn thành 1 khối "TÀI LIỆU" có đánh số [1], [2], ...
    tai_lieu = "\n\n".join(
        f"[{i}] ({d['doc_title']} › {d['heading']})\n{d['text']}" for i, d in enumerate(doan, 1))
    noi_dung = f"TÀI LIỆU:\n{tai_lieu}\n\nCÂU HỎI CỦA SINH VIÊN: {cau_hoi}"

    return {"answer": goi_llm(noi_dung), "sources": doan}


def goi_llm(noi_dung: str) -> str:
    """Gọi Gemini có xử lý lỗi tạm thời (503 quá tải, 429 hết hạn mức).
    Với mỗi model (model chính, rồi các model dự phòng): thử tối đa 3 lần, nghỉ 2s, 4s giữa các lần."""
    _khoi_tao()
    cau_hinh = types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT, temperature=0.2)
    loi_cuoi = None
    for model in [GEMINI_MODEL, *GEMINI_FALLBACK_MODELS]:
        for lan in range(3):
            try:
                return _llm.models.generate_content(model=model, contents=noi_dung, config=cau_hinh).text
            except errors.ServerError as e:          # 5xx: lỗi phía Google, thường tự hết
                loi_cuoi = e
                print(f"[{model}] lỗi {e.code}, thử lại lần {lan + 1}/3 ...")
                time.sleep(2 ** (lan + 1))
            except errors.ClientError as e:
                if e.code == 429:                    # hết hạn mức tạm thời -> cũng thử lại
                    loi_cuoi = e
                    time.sleep(2 ** (lan + 1))
                else:                                # 404 (sai tên model), 400, 403 (sai key)...: thử lại vô ích
                    loi_cuoi = e
                    print(f"[{model}] lỗi {e.code}: chuyển model khác")
                    break
    raise RuntimeError(f"Gemini không phản hồi: {loi_cuoi}")


def in_ket_qua(kq: dict):
    print("\n" + kq["answer"])
    if kq["sources"]:
        print("\nNguồn:")
        for i, d in enumerate(kq["sources"], 1):
            print(f"  [{i}] {d['doc_title']} › {d['heading']}  (distance {d['distance']:.2f})\n      {d['url']}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        in_ket_qua(tra_loi(" ".join(sys.argv[1:])))
    else:
        while True:
            c = input("\nCâu hỏi (Enter để thoát): ").strip()
            if not c:
                break
            in_ket_qua(tra_loi(c))
