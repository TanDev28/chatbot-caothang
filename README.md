# Chatbot hỗ trợ sinh viên Trường CĐ Kỹ thuật Cao Thắng

Hỏi đáp quy chế và chương trình đào tạo bằng RAG, tra cứu lịch học, lịch thi, phòng học, giảng viên bằng SQL. Back-end FastAPI.

## Tài liệu API (Swagger)

- File OpenAPI: [`docs/openapi.json`](docs/openapi.json) (mở bằng https://editor.swagger.io, chọn *File → Import file*).
- Swagger UI khi máy chủ đang chạy: http://localhost:8000/docs
- Xuất lại file sau khi sửa API: `python scripts/xuat_openapi.py`

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `server.py` | API FastAPI (sinh viên và quản trị) |
| `scripts/` | Điều phối chatbot, truy xuất RAG, công cụ SQL, nạp dữ liệu, bộ phân loại ý định, đánh giá |
| `static/` | Giao diện web |
| `data/` | CSDL lịch (SQLite), dữ liệu bộ phân loại, dữ liệu Sổ tay, bộ kiểm thử |
| `src/` | Tệp lịch gốc của nhà trường |
| `docs/` | Tài liệu thiết kế, đặc tả use case, ERD, đánh giá |

## Chạy trên máy (Python 3.13)

```bash
pip install -r requirements.txt -c constraints-docker.txt
copy .env.example .env        # rồi điền GEMINI_API_KEY và ADMIN_PASSWORD
uvicorn server:app --port 8000
```

Lần chạy đầu sẽ tải mô hình embedding BAAI/bge-m3 (khoảng 2 GB).

Mở http://localhost:8000 (chat) và http://localhost:8000/admin (quản trị).

## Chạy bằng Docker

Xem [`docs/HuongDan_Docker.md`](docs/HuongDan_Docker.md).

## Lưu ý

Dữ liệu sinh viên (MSSV) là dữ liệu giả lập. Không đưa tệp `.env` lên kho mã.
