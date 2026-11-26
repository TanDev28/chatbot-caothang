# Đóng gói chatbot Cao Thắng. Build:  docker compose up --build   (xem docs/HuongDan_Docker.md)
# Python 3.13 để khớp môi trường đã phát triển và kiểm thử (mô hình ý định và ChromaDB lưu bằng phiên bản này).
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    TOKENIZERS_PARALLELISM=false \
    HF_HOME=/opt/hf_cache

WORKDIR /app

# 1) PyTorch bản CPU (nhỏ hơn nhiều bản mặc định có CUDA; máy không cần GPU)
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu

# 2) Thư viện của dự án. constraints-docker.txt ghim các phiên bản quan trọng để dữ liệu và mô hình đã lưu (ChromaDB, mô hình ý định)
#    đọc được đúng như ở máy phát triển.
COPY requirements.txt constraints-docker.txt ./
RUN pip install -r requirements.txt -c constraints-docker.txt

# 3) Tải sẵn mô hình embedding vào ảnh (khoảng 2 GB) để chạy được mà không cần Internet khi khởi động
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-m3')"
ENV HF_HUB_OFFLINE=1

# 4) Mã nguồn, giao diện và dữ liệu khởi đầu (data/app.db và .env KHÔNG được đưa vào, xem .dockerignore)
COPY server.py ./
COPY scripts ./scripts
COPY static ./static
COPY data ./data
COPY src ./src

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=6s --start-period=240s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/info', timeout=5)" || exit 1

CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]
