# ERD và thiết kế cơ sở dữ liệu – Chatbot Cao Thắng

![ERD](ERD_ChatbotCaoThang.png)

*(Ảnh ERD: docs/ERD_ChatbotCaoThang.png. Có thể dán mã Mermaid bên dưới vào Draw.io: Arrange → Insert → Advanced → Mermaid để có ERD chỉnh sửa được.)*

## 1. Mã Mermaid

```mermaid
erDiagram
    LOP ||--o{ SINH_VIEN : "gồm"
    LOP ||--o{ BUOI_HOC : "có"
    LOP ||--o{ XEP_PHONG : "được xếp"
    LOP ||--o{ LICH_THI : "thi"
    LOP ||--o{ DOT_DAO_TAO : "theo kế hoạch"
    KY_HIEU ||--o{ DOT_DAO_TAO : "mô tả"
    USER ||--o{ KB_DOCUMENT : "tải lên"
    KB_DOCUMENT ||--o{ DOC_CHUNK : "được cắt thành"
    CONVERSATION ||--o{ MESSAGE : "gồm"
    CHAT_LOG ||--o| MESSAGE : "tạo ra"
    CHAT_LOG ||--o| FEEDBACK : "nhận"

    LOP { string ma_lop PK
          string khoa_hoc
          string he_dao_tao }
    SINH_VIEN { string mssv PK
                string ho_ten
                string ma_lop FK }
    BUOI_HOC { int id PK
               string ma_lop FK
               string gvcn
               string mon
               string gv
               int hoc_ky
               int thu
               string buoi
               int tiet_bd
               int tiet_kt }
    XEP_PHONG { string ma_lop PK
                int tuan PK
                string buoi PK
                string ma_phong }
    LICH_THI { int id PK
               string ma_lop FK
               string hoc_phan
               string thoi_gian
               date ngay_thi
               string phong }
    KY_HIEU { string ky_hieu PK
              string y_nghia
              string bo_mon }
    DOT_DAO_TAO { int id PK
                  string ma_lop FK
                  string ky_hieu FK
                  date tu_ngay
                  date den_ngay }
    USER { int id PK
           string username
           string password_hash
           string role
           int is_active
           string last_login }
    KB_DOCUMENT { int id PK
                  string title
                  string filename
                  int uploaded_by FK
                  string uploaded_at
                  int n_pages
                  int n_chunks }
    DOC_CHUNK { string id PK
                string doc_title FK
                string heading
                string url
                string text
                vector embedding }
    CONVERSATION { string id PK
                   string client_id
                   string title
                   string lop
                   string summary
                   int summary_upto }
    MESSAGE { int id PK
              string conversation_id FK
              int log_id FK
              string role
              string content }
    CHAT_LOG { int id PK
               string cau_hoi
               string tra_loi
               string cong_cu
               float ttft
               string model }
    FEEDBACK { int id PK
               int log_id FK
               int rating }
```

## 2. Các quan hệ

| Quan hệ | Bội số | Ý nghĩa |
|---|---|---|
| LOP – SINH_VIEN | 1 – N | Một lớp có nhiều sinh viên; mỗi sinh viên thuộc một lớp. |
| LOP – BUOI_HOC | 1 – N | Một lớp có nhiều buổi học trong thời khóa biểu. |
| LOP – XEP_PHONG | 1 – N | Một lớp được xếp phòng theo nhiều tuần và buổi. |
| LOP – LICH_THI | 1 – N | Một lớp có nhiều dòng lịch thi. |
| LOP – DOT_DAO_TAO | 1 – N | Một lớp có nhiều đợt trong kế hoạch đào tạo. |
| KY_HIEU – DOT_DAO_TAO | 1 – N | Một ký hiệu được dùng ở nhiều đợt. |
| USER – KB_DOCUMENT | 1 – N | Một quản trị viên tải lên nhiều tài liệu. |
| KB_DOCUMENT – DOC_CHUNK | 1 – N | Một tài liệu được cắt thành nhiều đoạn (lưu trong ChromaDB). |
| CONVERSATION – MESSAGE | 1 – N | Một cuộc trò chuyện gồm nhiều tin nhắn. |
| CHAT_LOG – MESSAGE | 1 – 0..1 | Mỗi nhật ký ứng với tối đa một tin nhắn trả lời của chatbot. |
| CHAT_LOG – FEEDBACK | 1 – 0..1 | Mỗi câu trả lời có tối đa một đánh giá (ràng buộc duy nhất). |

## 3. Từ điển dữ liệu

### LOP
Lớp học (ví dụ CĐ CNTT 24AI). Là trung tâm của dữ liệu lịch.

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| ma_lop | TEXT | PK | Tên lớp, ví dụ "CĐ CNTT 24AI" |
| khoa_hoc | TEXT |  | Khóa (2 chữ số cuối trong tên lớp, ví dụ 24) |
| he_dao_tao | TEXT |  | Hệ đào tạo: CĐ hoặc CĐN |

### SINH_VIEN
Sinh viên. Dữ liệu GIẢ LẬP (dữ liệu thật của trường chỉ có theo lớp).

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| mssv | TEXT(10) | PK | Mã số sinh viên gồm đúng 10 chữ số |
| ho_ten | TEXT |  | Họ tên (giả lập) |
| ma_lop | TEXT | FK → LOP | Lớp của sinh viên |

### BUOI_HOC
Một buổi học của lớp trong thời khóa biểu (các tiết liên tiếp cùng môn được gộp). Môn học và giảng viên lưu dạng chữ như trong thời khóa biểu gốc.

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| id | INTEGER | PK | Mã buổi học |
| ma_lop | TEXT | FK → LOP | Lớp học |
| gvcn | TEXT |  | Giáo viên chủ nhiệm (họ tên đầy đủ) |
| mon | TEXT |  | Môn học (tên viết tắt như trong thời khóa biểu) |
| gv | TEXT |  | Giảng viên dạy (tên viết tắt, ví dụ "N T T Thuận") |
| hoc_ky | INTEGER |  | 1 hoặc 2 |
| thu | INTEGER |  | 2 đến 7 là thứ Hai đến thứ Bảy, 8 là Chủ nhật |
| buoi | TEXT |  | Sáng hoặc Chiều |
| tiet_bd | INTEGER |  | Tiết bắt đầu |
| tiet_kt | INTEGER |  | Tiết kết thúc |

### XEP_PHONG
Lớp được xếp vào phòng nào, ở tuần nào, buổi nào (Lịch phòng học lý thuyết). Khóa chính ghép (ma_lop, tuan, buoi).

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| ma_lop | TEXT | PK, FK → LOP | Lớp |
| tuan | INTEGER | PK | Số tuần của học kỳ (1 đến 25) |
| buoi | TEXT | PK | Sáng hoặc Chiều |
| ma_phong | TEXT |  | Số phòng (ví dụ C4.2), hoặc ký hiệu như TT, DT, @n nếu tuần đó không học lý thuyết |

### LICH_THI
Lịch thi của lớp.

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| id | INTEGER | PK | Mã dòng lịch thi |
| ma_lop | TEXT | FK → LOP | Lớp thi |
| hoc_phan | TEXT |  | Học phần thi |
| thoi_gian | TEXT |  | Ngày giờ thi (dạng chữ như trong file gốc) |
| ngay_thi | DATE |  | Ngày thi chuẩn hóa |
| phong | TEXT |  | Phòng thi |
| ghi_chu | TEXT |  | Ghi chú |

### DOT_DAO_TAO
Một đợt trong kế hoạch đào tạo cả năm của lớp (các tuần liên tiếp cùng ký hiệu được gộp).

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| id | INTEGER | PK | Mã đợt |
| ma_lop | TEXT | FK → LOP | Lớp |
| ky_hieu | TEXT | FK → KY_HIEU | Ký hiệu của đợt |
| tu_ngay | DATE |  | Ngày bắt đầu |
| den_ngay | DATE |  | Ngày kết thúc |
| tuan_dau, tuan_cuoi | INTEGER |  | Tuần bắt đầu và kết thúc |

### KY_HIEU
Danh mục ký hiệu của lịch đào tạo (TT, DT, @n, HTCAM…).

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| ky_hieu | TEXT | PK | Ký hiệu |
| y_nghia | TEXT |  | Ý nghĩa (ví dụ TT = Thực tập tốt nghiệp) |
| bo_mon | TEXT |  | Bộ môn phụ trách |

### USER
Tài khoản quản trị. Sinh viên không có tài khoản (ẩn danh bằng mã trình duyệt).

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| id | INTEGER | PK | Mã người dùng |
| username | TEXT | UNIQUE | Tên đăng nhập |
| password_hash | TEXT |  | Mật khẩu đã băm (scrypt + muối), không lưu mật khẩu gốc |
| role | TEXT |  | Vai trò (hiện chỉ có admin) |
| is_active | INTEGER |  | 1 = đang hoạt động, 0 = bị khóa |
| created | TEXT |  | Thời điểm tạo |
| last_login | TEXT |  | Lần đăng nhập gần nhất |

### KB_DOCUMENT
Tài liệu Sổ tay trong cơ sở tri thức: ai tải lên, khi nào, bao nhiêu đoạn. Mỗi tài liệu được cắt thành nhiều đoạn (DOC_CHUNK) trong ChromaDB.

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| id | INTEGER | PK | Mã tài liệu |
| title | TEXT | UNIQUE | Tiêu đề (cũng là doc_title của các đoạn) |
| filename | TEXT |  | Tên tệp gốc |
| uploaded_by | INTEGER | FK → USER | Quản trị viên tải lên |
| uploaded_at | TEXT |  | Thời điểm tải lên |
| n_pages | INTEGER |  | Số trang |
| n_chunks | INTEGER |  | Số đoạn đã tạo |

### CONVERSATION
Một cuộc trò chuyện của một người dùng ẩn danh.

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| id | TEXT (UUID) | PK | Mã cuộc trò chuyện |
| client_id | TEXT |  | Mã ẩn danh do trình duyệt tạo |
| title | TEXT |  | Tiêu đề (từ câu hỏi đầu) |
| lop | TEXT |  | Lớp đã chọn khi trò chuyện |
| created, updated | TEXT |  | Thời điểm tạo và cập nhật cuối |
| summary | TEXT |  | Bản tóm tắt phần đầu của hội thoại dài (rỗng nếu chưa cần tóm tắt) |
| summary_upto | INTEGER |  | Đã tóm tắt đến tin nhắn có id này (các tin sau mốc này mới được đưa nguyên văn vào ngữ cảnh) |

### MESSAGE
Một tin nhắn (của người dùng hoặc của chatbot) trong cuộc trò chuyện.

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| id | INTEGER | PK | Mã tin nhắn |
| conversation_id | TEXT | FK → CONVERSATION | Cuộc trò chuyện chứa tin nhắn |
| log_id | INTEGER | FK → CHAT_LOG | Nhật ký tương ứng (chỉ có ở tin nhắn của chatbot) |
| role | TEXT |  | user hoặc assistant |
| content | TEXT |  | Nội dung |
| nguon | TEXT (JSON) |  | Các nguồn trích dẫn |
| ttft | REAL |  | Thời gian đến chữ đầu tiên (giây) |
| ts | TEXT |  | Thời điểm |

### CHAT_LOG
Nhật ký mỗi lượt hỏi đáp, dùng cho thống kê.

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| id | INTEGER | PK | Mã nhật ký (log_id) |
| ts | TEXT |  | Thời điểm |
| session_id | TEXT |  | Mã ẩn danh của người hỏi |
| cau_hoi | TEXT |  | Câu hỏi |
| tra_loi | TEXT |  | Câu trả lời |
| cong_cu | TEXT |  | Các công cụ đã dùng (so_tay, lich_hoc…) |
| ttft | REAL |  | Thời gian đến chữ đầu tiên (giây) |
| tong_thoi_gian | REAL |  | Tổng thời gian trả lời (giây) |
| model | TEXT |  | Model đã dùng |

### FEEDBACK
Đánh giá của người dùng cho một câu trả lời (tối đa một đánh giá cho mỗi câu trả lời).

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| id | INTEGER | PK | Mã đánh giá |
| log_id | INTEGER | FK → CHAT_LOG, UNIQUE | Câu trả lời được đánh giá |
| session_id | TEXT |  | Mã ẩn danh người đánh giá |
| rating | INTEGER |  | +1 (thích) hoặc −1 (không thích) |
| ts | TEXT |  | Thời điểm |

### DOC_CHUNK
Một đoạn tài liệu Sổ tay trong cơ sở dữ liệu vector ChromaDB (không phải bảng SQL).

| Cột | Kiểu | Khóa / ràng buộc | Mô tả |
|---|---|---|---|
| id | TEXT | PK | Mã đoạn |
| doc_title | TEXT (metadata) | FK → KB_DOCUMENT.title | Tên tài liệu chứa đoạn |
| heading | TEXT (metadata) |  | Mục (Chương/Điều) |
| url | TEXT (metadata) |  | Đường dẫn nguồn |
| text | TEXT |  | Nội dung đoạn (không quá 900 ký tự) |
| embedding | VECTOR(1024) |  | Vector BAAI/bge-m3 |

## 4. Mã SQL tạo bảng (thiết kế, cú pháp SQLite)

```sql
-- ===== Dữ liệu lịch (lich.db) =====
CREATE TABLE lop (
  ma_lop      TEXT PRIMARY KEY,          -- 'CĐ CNTT 24AI'
  khoa_hoc    TEXT,                      -- '24'
  he_dao_tao  TEXT                       -- 'CĐ' hoặc 'CĐN'
);
CREATE TABLE sinh_vien (
  mssv   TEXT PRIMARY KEY CHECK (length(mssv) = 10),
  ho_ten TEXT,
  ma_lop TEXT NOT NULL REFERENCES lop(ma_lop)
);
CREATE TABLE buoi_hoc (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  ma_lop   TEXT NOT NULL REFERENCES lop(ma_lop),
  gvcn     TEXT,                          -- giáo viên chủ nhiệm (họ tên đầy đủ)
  mon      TEXT,
  gv       TEXT,                          -- tên viết tắt, vd 'N T T Thuận'
  hoc_ky   INTEGER CHECK (hoc_ky IN (1, 2)),
  thu      INTEGER CHECK (thu BETWEEN 2 AND 8),   -- 8 = Chủ nhật
  buoi     TEXT CHECK (buoi IN ('Sáng', 'Chiều')),
  tiet_bd  INTEGER,
  tiet_kt  INTEGER
);
CREATE TABLE xep_phong (
  ma_lop    TEXT NOT NULL REFERENCES lop(ma_lop),
  tuan      INTEGER NOT NULL,
  buoi      TEXT NOT NULL,
  ma_phong  TEXT,                         -- 'C4.2' hoặc ký hiệu TT, DT, @n
  PRIMARY KEY (ma_lop, tuan, buoi)
);
CREATE TABLE lich_thi (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  ma_lop    TEXT NOT NULL REFERENCES lop(ma_lop),
  hoc_phan  TEXT, thoi_gian TEXT, ngay_thi DATE, phong TEXT, ghi_chu TEXT
);
CREATE TABLE ky_hieu (
  ky_hieu TEXT PRIMARY KEY, y_nghia TEXT, bo_mon TEXT
);
CREATE TABLE dot_dao_tao (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  ma_lop    TEXT NOT NULL REFERENCES lop(ma_lop),
  ky_hieu   TEXT REFERENCES ky_hieu(ky_hieu),
  tu_ngay   DATE, den_ngay DATE, tuan_dau INTEGER, tuan_cuoi INTEGER
);

-- ===== Tài khoản và tri thức (app.db) =====
CREATE TABLE users (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  username      TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,            -- scrypt + muối, không lưu mật khẩu gốc
  role          TEXT NOT NULL DEFAULT 'admin',
  is_active     INTEGER NOT NULL DEFAULT 1,
  created       TEXT, last_login TEXT
);
CREATE TABLE kb_document (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  title        TEXT UNIQUE NOT NULL,
  filename     TEXT,
  uploaded_by  INTEGER REFERENCES users(id),
  uploaded_at  TEXT, n_pages INTEGER, n_chunks INTEGER
);

-- ===== Hội thoại, nhật ký, phản hồi (app.db) =====
CREATE TABLE conversations (
  id TEXT PRIMARY KEY, client_id TEXT, title TEXT, lop TEXT, created TEXT, updated TEXT,
  summary TEXT,                          -- tóm tắt phần đầu hội thoại dài
  summary_upto INTEGER DEFAULT 0         -- đã tóm tắt đến tin nhắn có id này
);
CREATE TABLE chat_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, session_id TEXT, cau_hoi TEXT, tra_loi TEXT,
  cong_cu TEXT, ttft REAL, tong_thoi_gian REAL, model TEXT
);
CREATE TABLE messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  conversation_id TEXT REFERENCES conversations(id),
  role TEXT, content TEXT, nguon TEXT,
  log_id INTEGER REFERENCES chat_log(id),
  ttft REAL, ts TEXT
);
CREATE TABLE feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  log_id INTEGER UNIQUE REFERENCES chat_log(id),   -- mỗi câu trả lời chỉ được đánh giá 1 lần
  session_id TEXT,
  rating INTEGER CHECK (rating IN (1, -1)),
  ts TEXT
);
```

> DOC_CHUNK nằm trong ChromaDB (collection `so_tay_sinh_vien`), không phải bảng SQL.

## 5. Đối chiếu thiết kế với bản cài đặt

Dữ liệu lịch được nạp từ tệp Excel/PDF nên bản cài đặt dùng bảng phẳng, tên lớp lưu dạng chữ, chưa khai báo khóa ngoại trong SQLite. Mã SQL ở mục 4 là thiết kế đầy đủ với khóa ngoại; bảng dưới cho biết phần cài đặt tương ứng.

| Thực thể (thiết kế) | Bản cài đặt |
|---|---|
| LOP | Chưa có bảng riêng; cột lop (chữ) trong tkb, sinh_vien, lich_thi, lich_dao_tao, phong_hoc, tkb_chung |
| SINH_VIEN | sinh_vien (mssv, ho_ten, lop), dữ liệu giả lập |
| BUOI_HOC | tkb (lop, hk, buoi, gvcn, thu, tiet_bd, tiet_kt, mon, gv) và tkb_chung (môn chung nhiều lớp, thêm tuan, hinh_thuc, phong, tu_ngay, den_ngay) |
| XEP_PHONG | phong_hoc (lop, buoi, tuan, ma) |
| LICH_THI | lich_thi (lop, hoc_phan, thoi_gian, ngay_thi, phong, ghi_chu) |
| DOT_DAO_TAO | lich_dao_tao (lop, buoi, ky_hieu, y_nghia, tu_ngay, den_ngay, tuan_dau, tuan_cuoi) |
| KY_HIEU | ky_hieu (khoa, ky_hieu, y_nghia, bo_mon) |
| (bảng phụ của lich.db) | tuan (tuan, tu_ngay, den_ngay): quy đổi tuần ra ngày; meta (khoa, gia_tri): năm học, mốc tuần 1, ngày cuối HK1, thời điểm nạp |
| USER, KB_DOCUMENT | users và kb_document trong app.db (cài đặt bằng scripts/tai_khoan.py) |
| CONVERSATION, MESSAGE, CHAT_LOG, FEEDBACK | conversations, messages, chat_log, feedback (app.db) |
| DOC_CHUNK | Collection so_tay_sinh_vien trong ChromaDB (thư mục data/chroma) |
