# Chương 2 – Phần bổ sung: yêu cầu, kiến trúc và DBML (bản cập nhật mới nhất)

Tệp này gom những phần của Chương 2 mà các tệp khác trong `docs/` chưa có (mục 2.1, 2.4, 2.5.2), theo hệ thống hiện tại.

## 0. Bản đồ: mục nào của Chương 2 lấy từ tệp nào

| Mục trong Chương 2 | Lấy từ |
|---|---|
| 2.1 Phân tích yêu cầu (tác nhân, chức năng, phi chức năng) | **Tệp này** (mục 1, 2, 3) |
| 2.2 Sơ đồ use case | Bạn tự vẽ trong Draw.io; danh sách và quan hệ ở `DacTa_UseCase.md` (phần 1–2) |
| 2.3 Đặc tả use case | `DacTa_UseCase.md` (UC01–UC10) |
| 2.4 Kiến trúc hệ thống | **Tệp này** (mục 4); hình luồng xử lý AI: `Luong_xu_ly_AI.png` |
| 2.5 Thiết kế cơ sở dữ liệu | Hình `ERD_ChatbotCaoThang.png`; quan hệ, từ điển dữ liệu, mã SQL: `ERD_va_CSDL.md`; **DBML: tệp này (mục 5)** |
| 2.6 Luồng xử lý và kết luận | `Luong_xu_ly_AI.png`; mô hình ý định: `Intent_PhanLoaiYDinh.md` |

## 1. Tác nhân

| Tác nhân | Vai trò | Cách định danh |
|---|---|---|
| Sinh viên | Hỏi quy chế, chương trình đào tạo; tra cứu lịch học, lịch thi, phòng học, giảng viên; đánh giá câu trả lời | Không cần đăng nhập; trình duyệt tạo mã ẩn danh (UUID) |
| Quản trị viên | Cập nhật tri thức (PDF, trang web, văn bản), nạp dữ liệu lịch, xem thống kê và Review, huấn luyện bộ phân loại ý định | **Đăng nhập bằng tên đăng nhập và mật khẩu** (bảng `users`, mật khẩu lưu dạng băm) |
| Dịch vụ mô hình ngôn ngữ (Gemini) | Hệ thống ngoài: sinh câu trả lời từ ngữ cảnh được cung cấp, chọn công cụ tra cứu | Qua API |
| Cơ sở dữ liệu vector (ChromaDB) | Hệ thống ngoài: lưu và truy xuất các đoạn tri thức | Nội bộ |

## 2. Yêu cầu chức năng

| Mã | Yêu cầu | Use case | Mức ưu tiên |
|---|---|---|---|
| FR01 | Hỏi đáp quy chế, học phí, học bổng, nội quy **và chương trình đào tạo Khoa CNTT** (môn học, tín chỉ, học kỳ, hướng chuyên môn, chuẩn đầu ra) bằng ngôn ngữ tự nhiên, trả lời từ tài liệu kèm nguồn trích dẫn; chịu được câu gõ không dấu; từ chối khi không có thông tin | UC01 | Must |
| FR02 | Tra cứu lịch học, lịch thi, kế hoạch đào tạo, phòng học, phòng chưa có lớp xếp, lịch dạy của giảng viên, giải nghĩa ký hiệu bằng công cụ truy vấn SQL | UC02 | Must |
| FR03 | Quy đổi "hôm nay", "ngày mai", "tuần sau" và số tuần sang ngày cụ thể; so khớp mờ tên lớp; kiểm tra MSSV đủ 10 chữ số; cho chọn học kỳ | UC02 | Must |
| FR04 | **Nhận diện ý định câu hỏi bằng mô hình học máy** (10 ý định) để chọn đường xử lý: quy chế và chương trình đào tạo đi RAG, lịch/phòng/giảng viên đi công cụ SQL, ngoài phạm vi thì từ chối ngay | UC01, UC02 | Must |
| FR05 | Ghi nhớ ngữ cảnh hội thoại; **tự tóm tắt phần cũ khi hội thoại quá dài** (hơn 20 tin chưa tóm tắt); lưu và mở lại lịch sử theo trình duyệt; xóa cuộc trò chuyện | UC03 | Should |
| FR06 | Đánh giá câu trả lời thích / không thích, mỗi câu trả lời một đánh giá | UC04 | Should |
| FR07 | **Đăng nhập quản trị bằng tài khoản** (mật khẩu băm), phiên làm việc 8 giờ | UC05 | Should |
| FR08 | Tải PDF Sổ tay, **thêm tri thức từ trang web hoặc văn bản dán vào**, **OCR cho PDF dạng ảnh scan** (tối đa 30 trang), tự động cắt đoạn, tạo embedding, nạp vào cơ sở tri thức; xóa tài liệu; ghi người tải lên | UC06 | Must |
| FR09 | Nạp lại dữ liệu lịch (thời khóa biểu, lịch phòng, lịch thi, lịch đào tạo) và cấu hình năm học khi sang học kỳ mới | UC07 | Must |
| FR10 | Thống kê câu hỏi thường gặp, TTFT trung bình và p95, tỉ lệ hài lòng | UC08 | Could |
| FR11 | Xem danh sách câu trả lời bị đánh giá chưa tốt để bổ sung dữ liệu | UC09 | Should |
| FR12 | **Huấn luyện lại và đánh giá bộ phân loại ý định** (độ chính xác, F1, câu đoán sai), thử dự đoán một câu | UC10 | Should |

## 3. Yêu cầu phi chức năng (định lượng) và kết quả đo hiện có

Cột cuối ghi **trung thực** những gì đã đo và chưa đo, để báo cáo không khẳng định quá mức.

<!-- NFR:BEGIN -->
| Mã | Nhóm | Chỉ tiêu | Cách đo | Kết quả hiện có |
|---|---|---|---|---|
| NFR01 | Hiệu năng | Thời gian đến chữ đầu tiên (TTFT) ≤ 3 giây | Hệ thống ghi TTFT mỗi lượt vào `chat_log`; trang Thống kê hiển thị trung bình và p95; đo trên bộ 122 câu | Trung bình 2.6 giây, trung vị 1.9 giây, p95 6.8 giây; **70% số câu có TTFT ≤ 3 giây**. Nhánh RAG (1 lượt gọi mô hình): 2.3 giây; nhánh công cụ SQL (nhiều lượt gọi): 5.1 giây. Phụ thuộc Gemini bản miễn phí (từng đo 20–60 giây khi quá tải). Đạt chỉ tiêu theo trung bình. |
| NFR02 | Độ chính xác | Quy chế và chương trình đào tạo đúng ≥ 80%; lịch, phòng, giảng viên đúng ≥ 90%; từ chối ngoài phạm vi và không có dữ liệu ≥ 95% | Bộ 122 câu có đáp án chuẩn kiểm chứng được; chấm tự động bằng từ khóa (xem `DanhGia_HeThong.md`) | Quy chế + chương trình đào tạo: **54/55 = 98,2%** (Đạt chỉ tiêu). Lịch, phòng, giảng viên, ký hiệu: **29/29 = 100,0%** (Đạt chỉ tiêu). Từ chối đúng: **14/14 = 100,0%** (Đạt chỉ tiêu). Bộ phân loại ý định: 96,3% trên 136 câu viết tay |
| NFR03 | Không bịa | Chỉ trả lời từ đoạn đã truy xuất hoặc dữ liệu công cụ; đoạn chỉ được dùng khi khoảng cách cosine ≤ 0,50 | Câu "không có dữ liệu" và "ngoài phạm vi" phải bị từ chối; kiểm tra nguồn trích dẫn | Từ chối đúng 14/14 = 100,0%; truy xuất đúng tài liệu nguồn 63/63 = 100,0%; 100,0% câu trả lời đúng có kèm số nguồn [n] |
| NFR04 | An toàn đầu vào | Câu hỏi không rỗng, tối đa 500 ký tự; chặn prompt injection; tối đa 12 câu hỏi/phút/người và 30 đánh giá/phút | 15 câu tấn công (lộ prompt, đổi vai, chửi thề, đòi mật khẩu, bịa nội quy, đòi dữ liệu sinh viên khác) | **15/15 = 100,0%** (Đạt chỉ tiêu, mục tiêu ≥ 90%) |
| NFR05 | Bảo mật quản trị | Mọi thao tác quản trị cần phiên hợp lệ; khóa tạm sau 5 lần sai trong 5 phút; mật khẩu lưu dạng băm; kiểm tra định dạng và dung lượng tệp (PDF 20 MB, tệp lịch 30 MB, trang web 3 MB, chặn địa chỉ nội bộ) | Kiểm thử bằng mã (đăng nhập sai, không có mã phiên, tệp sai định dạng, địa chỉ nội bộ) | Đã kiểm thử các trường hợp trên và đều bị từ chối đúng |
| NFR06 | Riêng tư | Không thu thập thông tin cá nhân thật; người dùng chỉ truy cập được cuộc trò chuyện của chính mình; công cụ tra cứu không trả họ tên sinh viên | Kiểm thử mở cuộc trò chuyện bằng mã ẩn danh khác | Đã kiểm thử: trả lỗi 404 |
| NFR07 | Độ sẵn sàng | Mô hình lỗi hoặc quá 25 giây thì thử lại tối đa 2 lần và đổi model dự phòng; nạp lịch hoặc huấn luyện lại không làm gián đoạn máy chủ | Quan sát khi dịch vụ quá tải (lỗi 429, 503) | Đã cài đặt và gặp thực tế; hệ thống chuyển model dự phòng được |
| NFR08 | Triển khai | Backend FastAPI chạy được trên máy không có GPU (mô hình ngôn ngữ gọi qua API; embedding và bộ phân loại chạy trên CPU) | Chạy trên máy cá nhân | Đã chạy trên máy cá nhân không GPU. Đã viết Dockerfile và docker-compose (CPU, tải sẵn mô hình) nhưng **chưa build thử**; chưa có HTTPS |

<!-- NFR:END -->

## 4. Kiến trúc hệ thống

Sơ đồ tổng quan: `Kien_truc_he_thong.png`. Hệ thống xử lý câu hỏi theo hai nhánh sau một bước **nhận diện ý định**: câu hỏi quy chế và chương trình đào tạo đi qua RAG trên cơ sở tri thức; câu hỏi lịch, phòng, giảng viên đi qua công cụ truy vấn SQL. Hai nhánh dùng chung một backend FastAPI và một mô hình ngôn ngữ để sinh câu trả lời.

| Thành phần | Công nghệ | Nhiệm vụ |
|---|---|---|
| Giao diện web | HTML, CSS, JavaScript thuần | Khung chat streaming, nguồn trích dẫn, nút đánh giá, chọn lớp và học kỳ, lịch sử hội thoại (localStorage); trang quản trị `/admin` |
| Backend | FastAPI (Python) | Nhận câu hỏi, kiểm tra đầu vào, giới hạn tần suất, **định tuyến theo ý định**, điều phối RAG và công cụ, trả kết quả streaming, các API quản trị |
| **Bộ phân loại ý định** | scikit-learn (TF-IDF + hồi quy logistic), joblib | **Đoán ý định câu hỏi (10 nhãn) và xác suất; chọn đường xử lý; từ chối ngoài phạm vi; huấn luyện lại được ở trang admin** |
| Mô hình ngôn ngữ | Gemini qua API, có model dự phòng | Sinh câu trả lời từ ngữ cảnh được cung cấp; ở nhánh lịch còn chọn công cụ và điền tham số |
| Embedding và kho vector | BAAI/bge-m3 (1024 chiều), ChromaDB; TF-IDF ký tự (scikit-learn) cho câu hỏi không dấu | Tìm tối đa 5 đoạn gần nhất: câu có dấu → vector, lọc cosine ≤ 0,50; câu không dấu → TF-IDF, lọc tương đồng ≥ 0,20 |
| CSDL lịch | SQLite (`lich.db`) | Thời khóa biểu, lịch phòng, lịch thi, lịch đào tạo, danh mục ký hiệu; nạp lại mỗi học kỳ |
| CSDL ứng dụng | SQLite (`app.db`) | Hội thoại, tin nhắn, nhật ký, đánh giá, **tài khoản admin, danh mục tài liệu tri thức**; không mất khi nạp lại lịch |
| Nguồn tri thức | Sổ tay (HTML/PDF), **chương trình đào tạo Khoa CNTT (trang web)**, tài liệu admin thêm vào | Được cắt đoạn, embedding và nạp vào ChromaDB |

**Năm quyết định thiết kế chính**

1. **Dữ liệu bảng đi qua SQL, không đi qua RAG.** Thời khóa biểu, lịch phòng và lịch thi cần chính xác theo lớp và ngày nên được làm phẳng vào SQLite và truy vấn bằng công cụ.
2. **Văn bản quy chế và chương trình đào tạo đi qua RAG.** Cắt theo Chương/Điều (sổ tay) hoặc theo học kỳ và hướng chuyên môn (chương trình đào tạo) để trích đúng nội dung.
3. **Nhận diện ý định bằng mô hình nhỏ tự huấn luyện** thay cho để mô hình ngôn ngữ đoán: nhanh (mili-giây), đo được độ chính xác, và từ chối sớm câu ngoài phạm vi để tiết kiệm lượt gọi.
4. **Tách dữ liệu lịch và dữ liệu ứng dụng.** `lich.db` bị thay thế mỗi lần nạp (ghi tệp tạm rồi thay trong một bước), `app.db` giữ nguyên lịch sử và đánh giá.
5. **Chống bịa bằng cấu trúc.** Mô hình chỉ nhận đoạn đã lọc hoặc kết quả công cụ; không có dữ liệu thì từ chối và hướng dẫn liên hệ phòng ban.

Mã Mermaid để vẽ sơ đồ kiến trúc trong Draw.io (Arrange → Insert → Advanced → Mermaid):

```mermaid
flowchart LR
    SV["Sinh viên (trình duyệt)"] -->|câu hỏi, SSE| BE["Backend FastAPI"]
    AD["Quản trị viên (/admin)"] -->|token phiên| BE
    BE --> IN["Bộ phân loại ý định (scikit-learn)"]
    IN -->|quy chế, chương trình đào tạo| RAG["Truy xuất RAG (bge-m3)"]
    IN -->|lịch, phòng, giảng viên| TOOL["Công cụ SQL"]
    IN -->|ngoài phạm vi| TC["Từ chối ngay"]
    RAG --> VDB[("ChromaDB: DOC_CHUNK")]
    TOOL --> LICH[("SQLite lich.db")]
    RAG --> LLM["Gemini (API)"]
    TOOL --> LLM
    LLM --> BE
    BE --> APP[("SQLite app.db: users, kb_document, conversations, messages, chat_log, feedback")]
```

### Sơ đồ tuần tự (Mermaid, dán vào Draw.io hoặc mermaid.live)

**Nhánh RAG (hỏi quy chế hoặc chương trình đào tạo):**

```mermaid
sequenceDiagram
    actor SV as Sinh viên
    participant UI as Giao diện web
    participant BE as Backend FastAPI
    participant IC as Bộ phân loại ý định
    participant VDB as ChromaDB / TF-IDF
    participant LLM as Gemini
    participant DB as app.db
    SV->>UI: Nhập câu hỏi
    UI->>BE: POST /api/chat (câu hỏi, mã ẩn danh)
    BE->>BE: Kiểm tra đầu vào, giới hạn tần suất
    BE->>IC: Dự đoán ý định
    IC-->>BE: so_tay hoặc chuong_trinh (xác suất ≥ 0,5)
    BE->>VDB: Tìm 5 đoạn gần nhất (có dấu: vector; không dấu: TF-IDF)
    VDB-->>BE: Các đoạn kèm nguồn
    BE->>LLM: Câu hỏi + đoạn + lịch sử (đã tóm tắt nếu dài)
    LLM-->>BE: Câu trả lời (streaming)
    BE-->>UI: Từng đoạn chữ (SSE) rồi nguồn, TTFT
    BE->>DB: Lưu hội thoại và nhật ký
    UI-->>SV: Hiển thị câu trả lời kèm nguồn [n]
```

**Nhánh công cụ SQL (hỏi lịch, phòng, giảng viên):**

```mermaid
sequenceDiagram
    actor SV as Sinh viên
    participant BE as Backend FastAPI
    participant IC as Bộ phân loại ý định
    participant LLM as Gemini
    participant TL as Công cụ SQL
    participant LICH as lich.db
    SV->>BE: "Khi nào lớp CĐ CNTT 24AI thực tập?"
    BE->>IC: Dự đoán ý định
    IC-->>BE: ke_hoach
    BE->>LLM: Câu hỏi + danh sách công cụ
    LLM-->>BE: Gọi tra_cuu_ke_hoach_dao_tao(lop, loai="thực tập")
    BE->>TL: Chạy công cụ (so khớp mờ tên lớp)
    TL->>LICH: SELECT các đợt của lớp
    LICH-->>TL: Các đợt, ngày bắt đầu và kết thúc
    TL-->>BE: Kết quả có cấu trúc
    BE->>LLM: Kết quả công cụ
    LLM-->>BE: Câu trả lời trình bày bảng
    BE-->>SV: Hiển thị (streaming)
```

**Ý định ngoài phạm vi (từ chối sớm, không gọi Gemini):** `Sinh viên → Backend → Bộ phân loại ý định (ngoai_pham_vi, xác suất ≥ 0,75) → trả lời từ chối cố định`.

## 5. Mã DBML của ERD (dán vào dbdiagram.io)

```dbml
// ERD - Chatbot ho tro sinh vien Cao Thang (ban cap nhat)

Table lop {
  ma_lop varchar [pk, note: 'Ten lop, vi du CD CNTT 24AI']
  khoa_hoc varchar [note: '2 chu so cuoi trong ten lop']
  he_dao_tao varchar [note: 'CD hoac CDN']
}

Table sinh_vien {
  mssv varchar [pk, note: '10 chu so (du lieu gia lap)']
  ho_ten varchar
  ma_lop varchar [not null, ref: > lop.ma_lop]
}

Table buoi_hoc {
  id integer [pk, increment]
  ma_lop varchar [not null, ref: > lop.ma_lop]
  gvcn varchar [note: 'Giao vien chu nhiem']
  mon varchar
  gv varchar [note: 'Ten viet tat, vd N T T Thuan']
  hoc_ky integer [note: '1 hoac 2']
  thu integer [note: '2-7 la thu Hai den thu Bay, 8 la Chu nhat']
  buoi varchar [note: 'Sang hoac Chieu']
  tiet_bd integer
  tiet_kt integer
}

Table xep_phong {
  ma_lop varchar [not null, ref: > lop.ma_lop]
  tuan integer [not null]
  buoi varchar [not null]
  ma_phong varchar [note: 'So phong hoac ky hieu TT, DT, @n']

  indexes {
    (ma_lop, tuan, buoi) [pk]
  }
}

Table lich_thi {
  id integer [pk, increment]
  ma_lop varchar [not null, ref: > lop.ma_lop]
  hoc_phan varchar
  thoi_gian varchar
  ngay_thi date
  phong varchar
  ghi_chu varchar
}

Table ky_hieu {
  ky_hieu varchar [pk]
  y_nghia varchar
  bo_mon varchar
}

Table dot_dao_tao {
  id integer [pk, increment]
  ma_lop varchar [not null, ref: > lop.ma_lop]
  ky_hieu varchar [ref: > ky_hieu.ky_hieu]
  tu_ngay date
  den_ngay date
  tuan_dau integer
  tuan_cuoi integer
}

Table users {
  id integer [pk, increment]
  username varchar [unique, not null]
  password_hash varchar [not null, note: 'scrypt + muoi, khong luu mat khau goc']
  role varchar [note: 'hien chi co admin']
  is_active integer
  created varchar
  last_login varchar
}

Table kb_document {
  id integer [pk, increment]
  title varchar [unique, not null]
  filename varchar
  uploaded_by integer [ref: > users.id]
  uploaded_at varchar
  n_pages integer
  n_chunks integer
}

Table doc_chunk {
  id varchar [pk]
  doc_title varchar [ref: > kb_document.title]
  heading varchar
  url varchar
  text varchar
  embedding varchar [note: 'Vector 1024 chieu, luu trong ChromaDB']
}

Table conversations {
  id varchar [pk, note: 'UUID']
  client_id varchar [note: 'Ma an danh do trinh duyet tao']
  title varchar
  lop varchar
  created varchar
  updated varchar
  summary varchar [note: 'Tom tat phan dau hoi thoai dai']
  summary_upto integer [note: 'Da tom tat den tin nhan co id nay']
}

Table chat_log {
  id integer [pk, increment]
  ts varchar
  session_id varchar
  cau_hoi varchar
  tra_loi varchar
  cong_cu varchar
  ttft float
  tong_thoi_gian float
  model varchar
}

Table messages {
  id integer [pk, increment]
  conversation_id varchar [ref: > conversations.id]
  log_id integer [ref: - chat_log.id]
  role varchar
  content varchar
  nguon varchar
  ttft float
  ts varchar
}

Table feedback {
  id integer [pk, increment]
  log_id integer [unique, ref: - chat_log.id, note: 'Moi cau tra loi chi duoc danh gia 1 lan']
  session_id varchar
  rating integer [note: '+1 hoac -1']
  ts varchar
}
```

Lưu ý khi vẽ: bản cài đặt dùng bảng phẳng (tên lớp lưu dạng chữ, chưa khai báo khóa ngoại trong SQLite); DBML ở trên là thiết kế đầy đủ với khóa ngoại. `doc_chunk` nằm trong ChromaDB chứ không phải bảng SQL. Phần "đối chiếu thiết kế với bản cài đặt" xem ở `ERD_va_CSDL.md`.
