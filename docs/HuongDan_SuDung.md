# Hướng dẫn sử dụng chatbot (đưa vào báo cáo làm Phụ lục hoặc mục 3.11)

Mỗi bước ghi **[ẢNH]** là chỗ nhóm cần chụp màn hình thật để chèn vào.

## A. Dành cho sinh viên

### A.1. Truy cập
Mở trình duyệt, vào địa chỉ máy chủ của hệ thống (khi chạy thử trên máy: `http://localhost:8000`). Không cần đăng nhập, không cần tạo tài khoản. **[ẢNH: màn hình chào]**

### A.2. Đặt câu hỏi
1. Gõ câu hỏi vào ô nhập ở cuối màn hình (tối đa 500 ký tự), nhấn **Enter** hoặc nút gửi màu vàng.
2. Câu trả lời hiện dần từng chữ. Bên dưới có các nguồn trích dẫn **[1], [2]** (bấm vào để mở tài liệu gốc) và thời gian phản hồi.
3. Có thể gõ có dấu hoặc không dấu; hỏi nối tiếp như "còn ngày mai thì sao?" thì chatbot nhớ ngữ cảnh. **[ẢNH: một câu quy chế có trích dẫn]**

### A.3. Các loại câu hỏi hỗ trợ

| Loại | Ví dụ |
|---|---|
| Quy chế, nội quy, học phí, học bổng | "Sinh viên nộp học phí bằng cách nào?" |
| Chương trình đào tạo Khoa CNTT | "Hướng AI học kỳ 5 có những môn nào?" |
| Lịch học | "Lịch học ngày mai của CĐ CNTT 24AI" |
| Lịch thi | "Lớp 24AI thi môn nào tuần sau?" |
| Kế hoạch đào tạo cả năm | "Khi nào lớp mình đi thực tập?" |
| Phòng học | "Phòng C4.2 tuần này lớp nào học?", "C4.1 đến C4.6 phòng nào chưa có lớp xếp?" |
| Giảng viên | "Cô Nguyễn Thị Thanh Thuận dạy lớp nào?" |
| Giải nghĩa ký hiệu | "TT trong lịch đào tạo là gì?" |
| Tra theo MSSV (dữ liệu giả lập) | "Xem lịch học MSSV 0326000001" (MSSV gồm 10 chữ số) |

**[ẢNH: một câu tra lịch học trả về bảng]**

### A.4. Chọn lớp và học kỳ
Ở thanh bên, chọn **học kỳ** và **lớp** để không phải gõ lại tên lớp mỗi lần. Hệ thống tự chọn học kỳ theo ngày hiện tại; sinh viên có thể đổi. Dưới ô chọn có ngày cập nhật dữ liệu lịch. **[ẢNH: thanh bên]**

### A.5. Quản lý cuộc trò chuyện
- **Cuộc trò chuyện mới**: bắt đầu lại ngữ cảnh.
- Danh sách bên trái lưu các cuộc trò chuyện cũ trên **trình duyệt này**; bấm vào để mở lại, bấm biểu tượng xóa (có xác nhận) để xóa.
- Lịch sử gắn với trình duyệt, không đồng bộ giữa các thiết bị; xóa dữ liệu trình duyệt thì mất lịch sử.
- Có nút chuyển chế độ sáng hoặc tối.

### A.6. Đánh giá câu trả lời
Dưới mỗi câu trả lời có nút **👍** (hữu ích) và **👎** (chưa đúng). Mỗi câu chỉ đánh giá một lần; nút đã chọn được tô sáng. Câu bị 👎 được chuyển cho quản trị viên xem lại để bổ sung dữ liệu. **[ẢNH: nút đã tô sáng]**

### A.7. Lưu ý
- Chatbot có thể sai; hãy đối chiếu nguồn hoặc liên hệ Phòng Đào tạo khi cần chắc chắn.
- Chatbot chỉ trả lời trong phạm vi: quy chế, chương trình đào tạo CNTT, lịch học, lịch thi, phòng, giảng viên. Ngoài phạm vi sẽ được từ chối lịch sự.
- Lịch phòng học chỉ có cho khoảng một nửa số lớp và học kỳ 1; phòng "chưa có lớp xếp" không bảo đảm là phòng trống.
- Gửi quá 12 câu trong 1 phút sẽ bị tạm chặn.

---

## B. Dành cho quản trị viên

### B.1. Đăng nhập
Vào địa chỉ `/admin` (ví dụ `http://localhost:8000/admin`), nhập tên đăng nhập và mật khẩu. Phiên làm việc 8 giờ; sai quá 5 lần trong 5 phút thì bị khóa tạm. Tài khoản đầu tiên được tạo từ biến môi trường `ADMIN_PASSWORD` trong tệp `.env`. **[ẢNH: màn hình đăng nhập]**

### B.2. Các tab

| Tab | Chức năng | Cách dùng |
|---|---|---|
| **Thống kê** | Tổng số câu hỏi, thời gian phản hồi trung bình và p95, tỉ lệ hài lòng, câu hỏi hay gặp, số câu theo công cụ và theo ngày | Chỉ xem **[ẢNH]** |
| **Review** | Các câu trả lời bị 👎 (câu hỏi, câu trả lời, thời gian) | Xem để biết cần bổ sung tài liệu nào **[ẢNH]** |
| **Sổ tay** | Quản lý cơ sở tri thức | Xem B.3 **[ẢNH]** |
| **Dữ liệu lịch** | Cập nhật lịch khi sang học kỳ hoặc năm học mới | Xem B.4 **[ẢNH]** |
| **Ý định (AI)** | Xem độ chính xác bộ phân loại, thử dự đoán một câu, huấn luyện lại | Xem B.5 **[ẢNH]** |
| **Đánh giá** | Xem kết quả bộ kiểm thử 122 câu | Chỉ xem |

### B.3. Thêm tri thức (tab Sổ tay)
- **Tải PDF**: chọn hoặc kéo thả tệp (tối đa 20 MB), nhập tiêu đề, bấm **Xử lý**. Tải lại cùng tiêu đề thì thay bản cũ.
- **PDF dạng ảnh scan**: nếu hệ thống báo "không có lớp chữ", tick ô **OCR** rồi tải lại (tối đa 30 trang).
- **Thêm từ trang web**: dán đường dẫn http/https công khai (trang tối đa 3 MB); trang nạp bằng JavaScript có thể không lấy được chữ.
- **Dán văn bản**: nhập tiêu đề và nội dung (ví dụ thông báo mới).
- **Xóa tài liệu**: bấm xóa trong danh sách (có xác nhận).
- Sau khi xử lý, chatbot dùng được nội dung mới **ngay**, không cần khởi động lại.

### B.4. Cập nhật dữ liệu lịch (tab Dữ liệu lịch)
1. Nhập năm học, ngày **thứ Hai đầu tiên của tuần 1**, ngày cuối học kỳ 1.
2. Bấm **Thay file** cho từng loại tệp (thời khóa biểu, lịch phòng, lịch thi, lịch đào tạo; xls, xlsx, pdf, tối đa 30 MB).
3. Bấm **Nạp lại**. Hệ thống ghi vào bản tạm và chỉ thay bản cũ khi thành công; lỗi thì báo và giữ dữ liệu cũ. Xong sẽ hiện số lớp, số buổi, số dòng lịch thi.

### B.5. Huấn luyện bộ phân loại ý định (tab Ý định (AI))
Bấm **Huấn luyện lại** (mất vài giây): hệ thống đọc tập câu hỏi có nhãn, huấn luyện, đo trên tập kiểm tra và áp dụng ngay. Ô **Thử dự đoán** cho nhập một câu và xem ý định, xác suất, ba khả năng cao nhất.

### B.6. Đăng xuất
Nút **Đăng xuất** ở góc phải trên; nút **Trang chat** quay về giao diện sinh viên.

---

## C. Dành cho người triển khai

### C.1. Chạy trên máy (không Docker)
Yêu cầu: Python 3.13, kết nối Internet (gọi Gemini). Tạo tệp `.env` chứa khóa API và mật khẩu admin (xem `README.md`), cài thư viện từ `requirements.txt`, rồi:
```
uvicorn server:app --port 8000
```
Lần chạy đầu tải mô hình bge-m3 (khoảng 2 GB).

### C.2. Chạy bằng Docker
```
docker compose up -d --build
```
Chi tiết ở `HuongDan_Docker.md`. (Ghi chú trung thực trong báo cáo: đã viết nhưng chưa build thử.)

### C.3. Cập nhật dữ liệu định kỳ
Mỗi học kỳ: vào tab Dữ liệu lịch nạp tệp mới; khi có quy chế mới: tab Sổ tay; định kỳ xem tab Review để biết câu nào trả lời chưa tốt.
