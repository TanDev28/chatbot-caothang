# Hướng dẫn đóng gói và chạy chatbot bằng Docker

Docker đóng gói chương trình cùng đúng phiên bản Python, thư viện và mô hình vào một "ảnh" (image) để **chạy giống hệt nhau trên mọi máy**. Bạn cùng nhóm chỉ cần cài Docker, không cần cài Python hay thư viện.

> **Lưu ý trung thực:** các tệp Docker được viết theo cấu hình chuẩn nhưng **chưa được build thử** trên máy phát triển (lúc viết Docker Desktop chưa bật). Lần chạy đầu tiên của bạn chính là lần kiểm thử; nếu gặp lỗi, xem mục 7 và gửi lại thông báo lỗi để chỉnh.

## 0. Đã có bản cũ, giờ nhận bản mới (cập nhật mã)

Bản ngày 26/11/2026 có: công thức toán hiển thị đẹp (KaTeX), màu nút gửi theo chế độ sáng/tối, trả lời rõ hơn khi lịch đào tạo không có đợt được hỏi, và tài liệu mới trong `docs/`.

1. Trong thư mục **bản cũ**, dừng chương trình: `docker compose down` (**không** thêm `-v`).
2. Sao chép tệp `.env` của bản cũ ra chỗ khác.
3. Xóa (hoặc đổi tên) thư mục cũ, giải nén bản mới. **Giữ nguyên tên thư mục `chatbot-caothang`** để Docker dùng lại đúng dữ liệu cũ.
4. Chép `.env` vào thư mục mới.
5. Chạy: `docker compose up -d --build` (lần này nhanh hơn nhiều vì thư viện và mô hình đã có trong bộ nhớ đệm).
6. Mở http://localhost:8000 và nhấn **Ctrl+F5**.

Lịch sử chat, tài khoản và dữ liệu cũ được giữ lại vì nằm trong volume. Mã nguồn và giao diện được cập nhật vì nằm trong ảnh mới. Nếu muốn lấy cả **dữ liệu** mới từ gói (xóa lịch sử cục bộ), chạy `docker compose down -v` trước bước 5.

## 1. Người gửi (bạn): tạo gói để gửi

```bash
python scripts/dong_goi.py
```

Lệnh tạo tệp `chatbot-caothang-gui.zip` (khoảng 10 MB) nằm cạnh thư mục dự án. Gói **cố ý không chứa**: tệp `.env` (khóa Gemini, mật khẩu), `data/app.db` (lịch sử chat và tài khoản của bạn), `.venv`. Gửi tệp zip qua Zalo, email hoặc Drive.

**Không gửi `.env` và khóa API của bạn cho ai** (kể cả bạn cùng nhóm) qua tin nhắn; mỗi người tự tạo khóa riêng, miễn phí tại Google AI Studio (aistudio.google.com).

## 2. Người nhận (bạn cùng nhóm): chuẩn bị một lần

1. Cài **Docker Desktop** (docker.com/products/docker-desktop), mở lên và đợi biểu tượng cá voi báo "Engine running".
   - Windows: Docker Desktop cần WSL2 (trình cài đặt sẽ hướng dẫn bật).
   - Cấp cho Docker **ít nhất 4 GB RAM** (Settings → Resources). Mô hình embedding chiếm khoảng 2–3 GB khi chạy.
   - Trống khoảng **8 GB ổ đĩa** cho ảnh Docker.
2. Giải nén `chatbot-caothang-gui.zip`, mở terminal trong thư mục `chatbot-caothang`.
3. Tạo tệp cấu hình từ mẫu:

```bash
copy .env.example .env        # Windows (macOS/Linux: cp .env.example .env)
```

   Mở `.env` bằng Notepad và điền:
   - `GEMINI_API_KEY=` khóa của riêng bạn (lấy tại aistudio.google.com).
   - `ADMIN_PASSWORD=` mật khẩu quản trị tự đặt (từ 6 ký tự). Tài khoản admin sẽ được tạo tự động với tên **admin** và mật khẩu này ở lần chạy đầu.

## 3. Chạy

```bash
docker compose up --build
```

- **Lần đầu mất 10–20 phút**: tải PyTorch CPU, các thư viện và mô hình embedding (khoảng 2 GB). Những lần sau chạy trong vài giây.
- Khi thấy dòng `Uvicorn running on http://0.0.0.0:8000` là xong. Mô hình embedding nạp ở nền nên **câu hỏi đầu tiên có thể chậm khoảng 1 phút**.
- Mở trình duyệt:
  - Trang chat: **http://localhost:8000**
  - Trang quản trị: **http://localhost:8000/admin** (tên đăng nhập `admin`, mật khẩu là `ADMIN_PASSWORD`).

Chạy nền (không giữ cửa sổ terminal): `docker compose up -d --build`.

## 4. Các lệnh thường dùng

| Việc cần làm | Lệnh |
|---|---|
| Xem nhật ký (khi có lỗi) | `docker compose logs -f chatbot` |
| Xem trạng thái | `docker compose ps` (cột STATUS có `healthy` là ổn) |
| Dừng (dữ liệu vẫn giữ) | `docker compose down` |
| Chạy lại | `docker compose up -d` |
| Sau khi sửa mã nguồn | `docker compose up -d --build` |
| Xóa sạch dữ liệu, bắt đầu lại như ban đầu | `docker compose down -v` |
| Vào bên trong container | `docker compose exec chatbot bash` |
| Tạo thêm tài khoản admin | `docker compose exec chatbot python scripts/tao_admin.py ten_dang_nhap` |
| Nạp lại chương trình đào tạo CNTT từ web | `docker compose exec chatbot python scripts/nap_cntt.py` |
| Chạy bộ đánh giá truy xuất (không cần Gemini) | `docker compose exec chatbot python scripts/danh_gia.py truyxuat` |
| Chạy bộ đánh giá đầu-cuối (tốn hạn mức Gemini) | `docker compose exec chatbot python scripts/danh_gia.py e2e` |

Việc thêm tài liệu, nạp lịch, huấn luyện ý định đều làm được trực tiếp trên trang `/admin`.

## 5. Dữ liệu nằm ở đâu

- Dữ liệu (chỉ mục ChromaDB, lich.db, app.db gồm lịch sử và tài khoản, mô hình ý định) nằm trong **Docker volume** `chatbot_data`, nên `docker compose down` **không làm mất dữ liệu**. Lần đầu volume được chép từ dữ liệu có sẵn trong ảnh.
- Mỗi máy có volume riêng: lịch sử chat và tài khoản của bạn **không** đi theo gói gửi cho bạn cùng nhóm.
- Muốn cập nhật dữ liệu mới từ gói (ví dụ bạn gửi bản mới): giải nén bản mới rồi chạy `docker compose down -v` trước khi `up --build` (lưu ý lệnh này xóa lịch sử chat cục bộ).

## 6. Cách khác: gửi sẵn "ảnh" để người nhận khỏi build (chạy được khi không có mạng tốt)

Trên máy của bạn (sau khi đã `docker compose build` thành công):

```bash
docker save -o chatbot-caothang-image.tar chatbot-caothang:1.0
```

Tệp tar khoảng 5–6 GB (nén zip được còn khoảng 2 GB). Người nhận chỉ cần thêm `docker-compose.yml`, `.env` và chạy:

```bash
docker load -i chatbot-caothang-image.tar
docker compose up -d
```

(Trong `docker-compose.yml` có sẵn `image: chatbot-caothang:1.0`; nếu đã load ảnh thì có thể xóa dòng `build: .` để Docker khỏi build lại.)

## 7. Lỗi thường gặp

| Hiện tượng | Nguyên nhân và cách xử lý |
|---|---|
| `failed to connect to the docker API ... dockerDesktopLinuxEngine` | Docker Desktop chưa chạy. Mở Docker Desktop, đợi "Engine running" rồi chạy lại. |
| `env file .env not found` | Chưa tạo `.env`. Chạy `copy .env.example .env` rồi điền khóa. |
| Container thoát ngay, log báo `Chưa có GEMINI_API_KEY` | `.env` thiếu hoặc sai tên biến. Mở `.env`, kiểm tra đúng `GEMINI_API_KEY=...`. |
| Trả lời báo "đang quá tải" hoặc lỗi 429 | Hạn mức Gemini miễn phí; đợi vài phút hoặc dùng khóa khác. Không phải lỗi Docker. |
| Build lỗi ở bước `pip install` | Kiểm tra Internet; thử chạy lại. Nếu báo không tìm thấy một phiên bản trong `constraints-docker.txt`, gửi lại dòng lỗi để chỉnh phiên bản. |
| Build lỗi `no space left on device` | Hết ổ đĩa. Dọn bằng `docker system prune -a` (xóa ảnh không dùng) rồi build lại. |
| Container bị tắt/khởi động lại liên tục, log có `Killed` | Thiếu RAM. Tăng RAM cho Docker (Settings → Resources) lên ít nhất 4 GB. |
| Cổng 8000 đã được dùng | Đổi dòng `"8000:8000"` trong `docker-compose.yml` thành `"8080:8000"` rồi mở http://localhost:8080. |
| Câu hỏi đầu tiên rất chậm | Bình thường: mô hình embedding đang nạp ở nền (khoảng 1 phút). |

## 8. Cấu trúc các tệp Docker (để hiểu và giải thích)

| Tệp | Vai trò |
|---|---|
| `Dockerfile` | Công thức dựng ảnh: Python 3.13 → PyTorch CPU → thư viện (ghim phiên bản) → tải sẵn mô hình bge-m3 → chép mã nguồn và dữ liệu → chạy `uvicorn`. |
| `docker-compose.yml` | Khai báo cách chạy: cổng 8000, đọc `.env`, hai volume giữ dữ liệu, tự khởi động lại. |
| `constraints-docker.txt` | Ghim phiên bản các thư viện quan trọng. Quan trọng vì chỉ mục ChromaDB và mô hình ý định (joblib) phụ thuộc phiên bản thư viện đã tạo ra chúng. |
| `.dockerignore` | Loại khỏi ảnh: `.env`, `app.db`, báo cáo cá nhân, môi trường ảo. |
| `scripts/dong_goi.py` | Tạo gói zip để gửi, có kiểm tra tự động không lẫn `.env` hay `app.db`. |

Triển khai công khai (không chỉ chạy ở máy cá nhân) cần thêm HTTPS (ví dụ đặt Caddy hoặc Nginx phía trước), thay khóa Gemini miễn phí bằng gói có hạn mức, và sao lưu volume `chatbot_data`. Đây là hướng phát triển, chưa làm trong đồ án.
