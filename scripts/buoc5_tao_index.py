"""BƯỚC 5a: Biến từng chunk thành vector (embedding) và lưu vào ChromaDB.

Chạy:  python scripts/buoc5_tao_index.py
Đọc :  data/so_tay/chunks.json
Ghi  :  data/chroma/   (vector database)
"""
import json
import time

import chromadb
from sentence_transformers import SentenceTransformer

from config import CHROMA_DIR, CHUNKS_FILE, COLLECTION, EMBED_MODEL


def main():
    chunks = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
    print(f"Đọc {len(chunks)} chunk")

    # 1) Tải model (lần đầu sẽ tải từ internet và lưu cache, các lần sau dùng lại)
    print(f"Nạp model {EMBED_MODEL} ...")
    model = SentenceTransformer(EMBED_MODEL)

    # 2) Biến mỗi chunk thành 1 vector. Ta mã hóa 'embedding_text' (có kèm tên bài + mục).
    t0 = time.time()
    vectors = model.encode(
        [c["embedding_text"] for c in chunks],
        batch_size=16,                 # mã hóa 16 chunk một lượt cho nhanh
        normalize_embeddings=True,     # chuẩn hóa độ dài vector = 1 để so sánh cosine
        show_progress_bar=True,
    )
    print(f"Vector shape = {vectors.shape}  ({time.time() - t0:.0f}s)")
    # shape = (số chunk, số chiều) ; mỗi chunk là 1 điểm trong không gian nhiều chiều

    # 3) Lưu vào ChromaDB. Xóa bảng cũ nếu có để chạy lại không bị trùng.
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    col = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})

    col.add(
        ids=[c["id"] for c in chunks],
        embeddings=vectors.tolist(),
        documents=[c["text"] for c in chunks],            # văn bản gốc để hiển thị / đưa cho LLM
        metadatas=[{"doc_title": c["doc_title"], "heading": c["heading"], "url": c["url"]}
                   for c in chunks],
    )
    print(f"Đã lưu {col.count()} chunk vào ChromaDB tại {CHROMA_DIR}")


if __name__ == "__main__":
    main()
