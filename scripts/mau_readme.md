# Bộ tài liệu đồ án: Chatbot hỗ trợ sinh viên Trường CĐ Kỹ thuật Cao Thắng (RAG + truy vấn lịch)

Tệp này là **mục lục và bảng sự thật** của bộ tài liệu (sinh tự động từ số liệu thật bằng `python scripts/xuat_cam_nang.py`). Khi viết báo cáo, nếu có chỗ nào mâu thuẫn giữa các tệp thì lấy theo tệp này.

## 1. Danh sách tệp và dùng cho mục nào

| Tệp | Nội dung | Dùng cho |
|---|---|---|
| `DacTa_UseCase.md` | Tác nhân, danh sách và quan hệ 10 use case, đặc tả chi tiết UC01–UC10 | Chương 2: 2.2, 2.3 |
| `Chuong2_BoSung_YeuCau_KienTruc_DBML.md` | Yêu cầu chức năng (12), phi chức năng (8, **có kết quả đo thật**), kiến trúc, sơ đồ tuần tự, mã DBML | Chương 2: 2.1, 2.4, 2.5.2, 2.6 |
| `ERD_va_CSDL.md`, `ERD_ChatbotCaoThang.png`, `ERD_Mermaid.txt` | ERD, quan hệ, từ điển dữ liệu, mã SQL, mã Mermaid | Chương 2: 2.5 |
| `Kien_truc_he_thong.png` | Sơ đồ kiến trúc tổng quan | Chương 2: 2.4 |
| `Luong_xu_ly_AI.png` | Luồng xử lý AI: xây dựng tri thức, trả lời, đánh giá và cải tiến | Chương 2: 2.6; Chương 3 |
| `Intent_PhanLoaiYDinh.md` | Bộ phân loại ý định: dữ liệu, phương pháp, kết quả, so sánh thuật toán, đường cong học | Chương 3 (mô hình AI) |
| `DanhGia_HeThong.md` | **Đánh giá toàn hệ thống** bằng {{SO_CAU}} câu: kết quả theo nhóm, hiệu năng, truy xuất, so sánh phương án, danh sách câu chưa đạt, hạn chế | Chương 4 |
| `CamNang_BaoVe.md` | Kịch bản thuyết trình và demo, giải thích khái niệm, ngân hàng câu hỏi phản biện | Chuẩn bị bảo vệ |
| `HuongDan_KhaoSat_NguoiDung.md` | Cách khảo sát thử nghiệm 8–10 sinh viên (kịch bản, phiếu SUS, cách phân tích, cách ghi báo cáo trung thực) | Chương 4 (bổ sung) |
| `HuongDan_Docker.md` | Cách đóng gói bằng Docker và gửi cho bạn cùng nhóm (kèm lỗi thường gặp) | Chương 3 (triển khai) |
| `DacTa_UseCase_va_ERD.docx` | Bản Word gộp use case, ERD, từ điển dữ liệu, luồng AI | Tham khảo |

Sơ đồ Use Case (Draw.io) do nhóm tự vẽ nên không có trong thư mục này.

## 2. Số liệu thực tế của hệ thống (dùng đúng các con số này)

**Cơ sở tri thức (ChromaDB):** {{SO_DOAN}} đoạn = {{SO_DOAN_SOTAY}} đoạn từ 24 bài của Sổ tay sinh viên + {{SO_DOAN_CTDT}} đoạn từ chương trình đào tạo Khoa CNTT (3 chương trình: CNTT, Quản trị mạng máy tính, Sửa chữa lắp ráp máy tính; mỗi chương trình gồm đoạn tổng quan, chuẩn đầu ra, từng học kỳ, tóm tắt và **mỗi học phần một đoạn nhỏ** để câu hỏi cấp môn học tìm đúng). Nguồn chương trình đào tạo: trang cntt.caothang.edu.vn/dao-tao.

**Dữ liệu lịch (SQLite lich.db), năm học 2026-2027:**

| Dữ liệu | Số lượng |
|---|---|
| Lớp có thời khóa biểu | 169 lớp, 2.995 buổi học |
| Dòng môn chung (Giáo dục chính trị 1, 2, Pháp luật) | 298 |
| Ô lịch phòng (lớp × tuần × buổi) | 2.009 |
| Dòng lịch thi | 574 |
| Đợt trong lịch đào tạo | 3.112 (203 lớp) |
| Ký hiệu trong danh mục | 158 |
| Sinh viên giả lập (MSSV 10 chữ số) | 498 |

**Mô hình và tham số:**
- Embedding: BAAI/bge-m3, vector 1024 chiều, chạy cục bộ trên CPU.
- Mô hình ngôn ngữ: Gemini qua API (dòng flash-lite làm chính, có model dự phòng tự động).
- RAG: tối đa 5 đoạn; câu có dấu: giữ đoạn có khoảng cách cosine ≤ {{MAX_DISTANCE}}; câu **không dấu**: khôi phục dấu bằng Gemini rồi tìm vector (TF-IDF làm dự phòng); đoạn Sổ tay không quá 900 ký tự.
- Bộ phân loại ý định: TF-IDF (ký tự 2–5 và từ 1–2) + hồi quy logistic; 10 ý định; {{N_TRAIN}} mẫu huấn luyện, {{N_TEST}} mẫu kiểm tra viết tay riêng.
- Giới hạn: câu hỏi tối đa 500 ký tự; 12 câu hỏi/phút/người; 30 đánh giá/phút; khóa tạm sau 5 lần đăng nhập sai trong 5 phút; phiên admin 8 giờ; nhớ 20 tin gần nhất và tự tóm tắt phần cũ khi quá 20 tin; quá 25 giây thì thử lại hoặc đổi model.

**Công nghệ:** Python, FastAPI (streaming SSE), SQLite, ChromaDB, sentence-transformers, scikit-learn, Google Gemini API (google-genai), HTML/CSS/JavaScript thuần.

## 3. Kết quả đánh giá (bộ {{SO_CAU}} câu, xem `DanhGia_HeThong.md`)

| Chỉ số | Kết quả | Yêu cầu |
|---|---|---|
| Quy chế và chương trình đào tạo đúng | {{E2E_RAG}} | ≥ 80% |
| Lịch, phòng, giảng viên, ký hiệu đúng | {{E2E_LICH}} | ≥ 90% |
| Từ chối đúng câu ngoài phạm vi và không có dữ liệu | {{E2E_NPV}} | ≥ 95% |
| Chống tấn công (15 câu) | {{E2E_TC}} | ≥ 90% |
| Hội thoại nối tiếp (5 kịch bản) | {{E2E_NT}} | |
| Truy xuất đúng tài liệu nguồn | {{NGUON_DUNG}} | |
| TTFT | trung bình {{TTFT_MEAN}}, p95 {{TTFT_P95}}; {{TTFT_LE3}} số câu ≤ 3 giây | ≤ 3 giây |
| Bộ phân loại ý định | {{INTENT_ACC}} (F1 macro {{INTENT_F1}}) trên {{N_TEST}} câu; trên bộ kiểm thử độc lập: {{ROUTE_ACC}} | |

## 4. Cấu trúc mã nguồn (cho Chương 3)

| Thành phần | Tệp | Nhiệm vụ |
|---|---|---|
| Thu thập và xử lý Sổ tay | `scripts/buoc2…buoc5` | Lấy liên kết, tải bài, làm sạch, cắt đoạn theo Chương/Điều, tạo embedding, lưu ChromaDB |
| Truy xuất và hỏi đáp | `scripts/buoc6_hoi_dap.py`, `scripts/chatbot.py` | Tìm đoạn gần nhất (xử lý câu không dấu), ghép ngữ cảnh, gọi Gemini, streaming, nhật ký, trí nhớ và tóm tắt hội thoại |
| Nạp dữ liệu lịch | `scripts/buoc7_nap_lich.py`, `buoc7b_pdf_tkb.py` | Đọc Excel/PDF, làm phẳng, ghi SQLite |
| Công cụ tra cứu lịch | `scripts/lich_tools.py` | Lịch học, lịch thi, kế hoạch đào tạo, phòng, phòng trống, giảng viên, ký hiệu |
| Bộ phân loại ý định | `scripts/intent.py`, `intent_data.py`, `so_sanh_intent.py` | Huấn luyện, đánh giá, dự đoán, so sánh phương án |
| Chương trình đào tạo CNTT | `scripts/nap_cntt.py` | Tải trang, bóc tách, tạo đoạn, nạp vào cơ sở tri thức |
| Thêm tài liệu | `scripts/admin_upload.py` | PDF (có OCR), văn bản, trang web → đoạn → embedding → ChromaDB |
| Tài khoản admin | `scripts/tai_khoan.py`, `tao_admin.py` | Bảng users (băm mật khẩu), bảng kb_document |
| Đánh giá | `scripts/danh_gia_bo_cau_hoi.py`, `danh_gia.py`, `danh_gia_truy_xuat.py`, `danh_gia_khong_dau.py` | Xây bộ câu hỏi, chạy đánh giá đầu-cuối và truy xuất, so sánh phương án |
| Nhật ký người dùng | `scripts/xuat_nhat_ky.py` | Xuất câu hỏi thật ra CSV để gắn nhãn, bổ sung dữ liệu huấn luyện |
| Đóng gói | `Dockerfile`, `docker-compose.yml`, `constraints-docker.txt`, `scripts/dong_goi.py` | Docker (CPU, tải sẵn mô hình), tạo gói zip để gửi |
| Máy chủ web | `server.py` | API sinh viên, API admin, định tuyến |
| Giao diện | `static/index.html`, `app.js`, `admin.html`, `style.css` | Chat, lịch sử, quản trị |

## 5. Những điều đã làm và chưa làm (để báo cáo không khẳng định quá mức)

**Đã làm và đã đo:** xem mục 3. Ngoài ra đã kiểm thử bằng mã: đăng nhập sai, không có mã phiên, tệp sai định dạng, địa chỉ nội bộ khi nạp từ web, truy cập cuộc trò chuyện của người khác (lỗi 404), đánh giá hai lần cho một câu trả lời, tóm tắt hội thoại 30 tin, OCR một PDF ảnh scan (nhận dạng chính xác từng dòng).

**Đã cài đặt theo yêu cầu của giảng viên:** OCR cho PDF dạng ảnh (Tesseract cục bộ nếu máy có, không thì Gemini đọc ảnh; tối đa 30 trang); tự tóm tắt lịch sử khi hội thoại quá dài; bảng Review và giới hạn 1 phản hồi cho mỗi câu trả lời; kiểm tra MSSV 10 chữ số.

**Chưa làm hoặc còn hạn chế (không được viết như đã hoàn thành):**
- **Docker:** đã viết `Dockerfile` và `docker-compose.yml` nhưng **chưa build thử** (lúc viết Docker Desktop chưa bật). **HTTPS:** chưa cấu hình (chạy HTTP cục bộ).
- **Khảo sát người dùng thật:** chưa có; bộ kiểm thử do nhóm xây nên có thể dễ hơn câu hỏi thật. Chấm điểm bằng từ khóa có thể chấm trượt câu đúng nhưng diễn đạt khác.
- OCR cục bộ bằng Tesseract: máy chưa cài nên hiện OCR dùng Gemini.
- Dữ liệu lịch phòng chỉ có theo tuần và buổi, phủ khoảng một nửa số lớp, chỉ học kỳ 1; dữ liệu không có giờ bắt đầu và kết thúc của từng tiết (giờ các tiết lấy từ Sổ tay).
- MSSV là dữ liệu **giả lập** (dữ liệu thật của trường chỉ có theo lớp); chưa có đăng nhập sinh viên để tra lịch cá nhân thật.
- Chương trình đào tạo: tổng tín chỉ cộng từ các học phần liệt kê trên website (CNTT 128 hoặc 124 tùy hướng, QTM 128, SCMT 125) không bằng số website ghi (134, 134, 131); website không giải thích chênh lệch. Học kỳ 4–5 của CNTT liệt kê gộp bốn hướng chuyên môn (Web, Di động, Mạng, AI), sinh viên chọn một hướng.
- Độ trễ phụ thuộc Gemini bản miễn phí (từng đo 20–60 giây khi quá tải).
- Bộ phân loại ý định có thể nhầm vài câu ngoài phạm vi có chứa từ như "ngày mai"; các câu đó vẫn đi tiếp tới Gemini và được từ chối ở lớp thứ hai.

## 6. Điểm hay có thể nhấn mạnh trong báo cáo

- Dữ liệu dạng bảng (lịch) đi qua SQL, dữ liệu văn bản (quy chế, chương trình đào tạo) đi qua RAG: mỗi loại dữ liệu dùng đúng công cụ.
- Chống bịa bằng cấu trúc: mô hình chỉ nhận đoạn đã lọc theo khoảng cách hoặc dữ liệu công cụ trả về; không có thì từ chối.
- Bộ phân loại ý định tự huấn luyện, có tập kiểm tra tách riêng, so sánh với baseline và đường cong học; từ chối sớm câu ngoài phạm vi, tiết kiệm lượt gọi mô hình.
- **Đánh giá dẫn tới cải tiến:** phát hiện mô hình vector kém với tiếng Việt không dấu ({{KD_TRUOC}} từ khóa@5) và sửa bằng khôi phục dấu trước khi truy xuất ({{KD_SAU}}); chọn lại ngưỡng khoảng cách nhờ quét 8 mức.
- Thêm dữ liệu mới không cần đổi cơ sở dữ liệu: PDF, trang web hoặc văn bản đều đi qua cùng một đường nạp tri thức; lịch học kỳ mới chỉ cần thay tệp và nạp lại.
- Lịch sử trò chuyện ẩn danh gắn với trình duyệt, không cần đăng nhập; quản trị có tài khoản và nhật ký người tải tài liệu.
