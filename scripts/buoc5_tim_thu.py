"""BƯỚC 5b: Gõ câu hỏi, xem hệ thống tìm ra những đoạn nào.

Chạy:  python scripts/buoc5_tim_thu.py "điều kiện xét học bổng là gì"
Hoặc:  python scripts/buoc5_tim_thu.py          (chế độ hỏi liên tục, Enter trống để thoát)
"""
import sys

import chromadb
from sentence_transformers import SentenceTransformer

from config import CHROMA_DIR, COLLECTION, EMBED_MODEL

TOP_K = 5   # lấy 5 đoạn giống nhất


def tim(model, col, cau_hoi: str):
    # Câu hỏi cũng phải biến thành vector bằng ĐÚNG model đã dùng để tạo index
    q = model.encode([cau_hoi], normalize_embeddings=True)
    kq = col.query(query_embeddings=q.tolist(), n_results=TOP_K)
    # kq là dict chứa các danh sách lồng nhau; [0] vì ta chỉ hỏi 1 câu
    for i in range(len(kq["ids"][0])):
        khoang_cach = kq["distances"][0][i]            # càng NHỎ càng giống (cosine distance)
        meta = kq["metadatas"][0][i]
        print(f"\n#{i+1}  distance={khoang_cach:.3f}  | {meta['doc_title']} › {meta['heading']}")
        print("   ", kq["documents"][0][i][:300].replace("\n", " "), "...")


def main():
    model = SentenceTransformer(EMBED_MODEL)
    col = chromadb.PersistentClient(path=str(CHROMA_DIR)).get_collection(COLLECTION)

    if len(sys.argv) > 1:
        tim(model, col, " ".join(sys.argv[1:]))
        return
    while True:
        cau_hoi = input("\nCâu hỏi (Enter để thoát): ").strip()
        if not cau_hoi:
            break
        tim(model, col, cau_hoi)


if __name__ == "__main__":
    main()
