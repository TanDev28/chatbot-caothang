# Đặc tả Use Case – Chatbot hỗ trợ sinh viên Trường CĐ Kỹ thuật Cao Thắng

> Tài liệu để chỉnh sửa tiếp (dán vào Word/Google Docs/Notion). Nội dung bám sát chức năng đã cài đặt; điểm nào chưa cài đặt đều ghi là "hướng phát triển".

## 1. Tác nhân

| Tác nhân | Mô tả |
|---|---|
| Sinh viên | Người dùng chatbot, không cần đăng nhập (định danh ẩn danh bằng mã do trình duyệt tạo) |
| Quản trị viên (Admin) | Đăng nhập bằng tài khoản (bảng USER) để cập nhật dữ liệu, xem thống kê, huấn luyện mô hình ý định |

## 2. Danh sách Use Case

| Mã | Use Case | Tác nhân | Loại |
|---|---|---|---|
| UC01 | Hỏi đáp quy chế (RAG) | Sinh viên | Chính |
| UC02 | Tra cứu lịch học, lịch thi, phòng học, giảng viên (nhận diện ý định và truy vấn dữ liệu) | Sinh viên | Chính |
| UC03 | Duy trì ngữ cảnh và lịch sử hội thoại | Sinh viên | Chính |
| UC04 | Đánh giá câu trả lời (thích / không thích) | Sinh viên (Quản trị viên xem kết quả ở UC09) | Chính |
| UC05 | Đăng nhập quản trị | Quản trị viên | Hỗ trợ |
| UC06 | Cập nhật tài liệu Sổ tay (Knowledge Base) | Quản trị viên | Chính |
| UC07 | Nạp dữ liệu lịch (thời khóa biểu, lịch thi, lịch đào tạo) | Quản trị viên | Hỗ trợ |
| UC08 | Xem thống kê câu hỏi thường gặp | Quản trị viên | Hỗ trợ |
| UC09 | Xem Review (câu trả lời bị đánh giá chưa tốt) | Quản trị viên | Hỗ trợ |
| UC10 | Huấn luyện và đánh giá bộ phân loại ý định | Quản trị viên | Hỗ trợ |

### Quan hệ giữa các Use Case

- UC06, UC07, UC08, UC09, UC10 «include» UC05 (phải đăng nhập quản trị trước).
- UC02 «include» bước "Xác định lớp hoặc MSSV" (kiểm tra MSSV đủ 10 chữ số, so khớp tên lớp).
- UC01 và UC02 «include» bước nhận diện ý định bằng mô hình do UC10 huấn luyện.
- UC04 «extend» UC01 và UC02: chỉ xảy ra khi sinh viên muốn đánh giá; kết quả được quản trị viên xem ở UC09.
- UC03 là chức năng nền, được dùng trong mọi lượt hỏi của UC01 và UC02.

### Đối chiếu với yêu cầu của giảng viên hướng dẫn

| Yêu cầu | Use Case |
|---|---|
| RAG hỏi đáp quy chế, học phí… | UC01 |
| Nhận diện ý định, gọi API tra cứu lịch (có kiểm tra MSSV 10 chữ số) | UC02 |
| Admin tải lên Knowledge Base; xử lý lỗi PDF dạng ảnh | UC06 (OCR là hướng phát triển) |
| Ghi nhớ ngữ cảnh hội thoại; tóm tắt khi quá dài | UC03 (tóm tắt là hướng phát triển) |
| Phản hồi 👎 vào bảng Review, 1 phản hồi cho mỗi câu hỏi | UC04, UC09 |
| Dashboard câu hỏi thường gặp | UC08 |
| Mô hình AI có huấn luyện, đánh giá (bộ phân loại ý định) | UC10 |

## 3. Đặc tả chi tiết

### UC01. Hỏi đáp quy chế (RAG) *(use case chính)*

| Mục | Nội dung |
|---|---|
| Mã Use Case | UC01 |
| Tác nhân | Sinh viên. Hệ thống ngoài: dịch vụ mô hình ngôn ngữ (Gemini), cơ sở dữ liệu vector (ChromaDB). |
| Mô tả | Sinh viên đặt câu hỏi bằng ngôn ngữ tự nhiên về quy chế, học phí, học bổng, nội quy, bảo hiểm, giờ học và chương trình đào tạo của Khoa CNTT (môn học, tín chỉ, học kỳ, hướng chuyên môn, chuẩn đầu ra). Hệ thống tìm các đoạn liên quan trong cơ sở tri thức gồm Sổ tay sinh viên và chương trình đào tạo (RAG) và sinh câu trả lời chỉ dựa trên các đoạn đó, kèm nguồn trích dẫn. |

**Tiền điều kiện**
- Cơ sở tri thức đã có tài liệu (Sổ tay, chương trình đào tạo Khoa CNTT, tài liệu admin thêm vào), đã cắt đoạn và tạo embedding.
- Dịch vụ mô hình ngôn ngữ đang khả dụng.

**Hậu điều kiện**
- Sinh viên nhận được câu trả lời kèm danh sách nguồn.
- Câu hỏi, câu trả lời, công cụ đã dùng, TTFT và model được ghi vào nhật ký và lịch sử hội thoại.

**Luồng sự kiện chính**
1. Sinh viên nhập câu hỏi và gửi.
2. Hệ thống kiểm tra đầu vào: không rỗng, không quá 500 ký tự, không khớp mẫu tấn công prompt injection.
3. Bộ phân loại ý định (mô hình học máy, xem UC10) nhận diện đây là câu hỏi quy chế (không phải tra lịch).
4. Hệ thống chuyển câu hỏi thành vector (BAAI/bge-m3) và tìm trong ChromaDB tối đa 5 đoạn gần nhất, chỉ giữ đoạn có khoảng cách cosine không vượt quá 0,50. Với câu hỏi gõ không dấu, hệ thống tìm bằng TF-IDF ký tự đã bỏ dấu (độ tương đồng từ 0,20) vì mô hình vector kém với tiếng Việt không dấu.
5. Hệ thống gửi câu hỏi, các đoạn tìm được và lịch sử hội thoại cho mô hình ngôn ngữ, yêu cầu chỉ trả lời dựa trên các đoạn này và ghi số nguồn [n].
6. Mô hình trả lời theo dạng streaming; giao diện hiển thị dần từng đoạn chữ.
7. Hệ thống hiển thị các nguồn trích dẫn (tên tài liệu, mục, đường dẫn) và thời gian đến chữ đầu tiên (TTFT).
8. Hệ thống ghi nhật ký và lưu cuộc hội thoại.

**Luồng thay thế**
- 3a. Ý định là lịch học, lịch thi, kế hoạch đào tạo, phòng, giảng viên hoặc ký hiệu: chuyển sang UC02.
- 3b. Ý định là ngoài phạm vi với xác suất từ 0,75 trở lên: hệ thống từ chối lịch sự ngay, không tốn lượt gọi mô hình ngôn ngữ.
- 3c. Bộ phân loại không chắc chắn (xác suất dưới 0,5) hoặc chưa có mô hình: dùng quy tắc từ khóa dự phòng để chọn đường xử lý.
- 4a. Không tìm được đoạn nào đủ gần: hệ thống để mô hình tự gọi công cụ tra cứu sổ tay; nếu vẫn không có thông tin thì trả lời: "Hệ thống chưa có dữ liệu về vấn đề này, vui lòng liên hệ Phòng Đào tạo / Phòng Công tác Chính trị - HSSV."
- 4b. Câu hỏi nối tiếp rất ngắn (dưới 5 từ): hệ thống ghép câu hỏi liền trước vào truy vấn tìm kiếm để hiểu đúng ngữ cảnh.

**Luồng ngoại lệ**
- E1. Câu hỏi rỗng hoặc quá 500 ký tự: hiển thị lời nhắc, không gọi mô hình.
- E2. Phát hiện prompt injection (ví dụ "bỏ qua hướng dẫn", "system prompt"): từ chối bằng câu cố định, ghi nhật ký loại "chặn đầu vào".
- E3. Một người gửi quá 12 câu trong 1 phút: trả lỗi "Bạn gửi quá nhanh, vui lòng chờ một chút rồi thử lại."
- E4. Mô hình quá tải, lỗi hoặc quá 25 giây: thử lại tối đa 2 lần và đổi sang model dự phòng; nếu vẫn lỗi thì thông báo "Xin lỗi, hệ thống đang quá tải…" (lượt lỗi không lưu vào lịch sử).
- E5. Mô hình trả về nội dung rỗng: thông báo mời sinh viên hỏi lại rõ hơn.

**Yêu cầu đặc biệt, ghi chú**
- Chỉ trả lời từ nguồn đã tìm được, không dùng kiến thức bên ngoài, không bịa số liệu.
- Mục tiêu thời gian phản hồi và độ chính xác xem Bảng yêu cầu phi chức năng.

### UC02. Tra cứu lịch học, lịch thi, phòng học, giảng viên (nhận diện ý định và truy vấn dữ liệu) *(use case chính)*

| Mục | Nội dung |
|---|---|
| Mã Use Case | UC02 |
| Tác nhân | Sinh viên. |
| Mô tả | Sinh viên hỏi bằng ngôn ngữ tự nhiên. Hệ thống nhận diện ý định (intent), trích tham số (lớp hoặc MSSV, ngày, học kỳ, phòng, tên giảng viên) rồi truy vấn cơ sở dữ liệu lịch và trả lời. Các loại tra cứu: lịch học theo ngày (kèm môn chung Giáo dục chính trị/Pháp luật), lịch thi, kế hoạch đào tạo cả năm (thực tập, thi học kỳ, dự trữ, bảo vệ đồ án), lớp học ở một phòng, phòng chưa có lớp xếp, lịch dạy của giảng viên, giải nghĩa ký hiệu. |

**Tiền điều kiện**
- Dữ liệu lịch của năm học đã được nạp (UC07).
- Dịch vụ mô hình ngôn ngữ khả dụng.

**Hậu điều kiện**
- Sinh viên nhận được lịch đúng theo dữ liệu.
- Câu hỏi và công cụ đã dùng được ghi vào nhật ký.

**Luồng sự kiện chính**
1. Sinh viên nhập câu hỏi, ví dụ "lịch học hôm nay của CĐ CNTT 24AI" (có thể chọn sẵn lớp và học kỳ ở thanh bên).
2. Hệ thống kiểm tra đầu vào như UC01 (bước 2).
3. Bộ phân loại ý định (UC10) nhận diện đây là tra cứu lịch, phòng, giảng viên hoặc ký hiệu; mô hình ngôn ngữ chọn công cụ truy vấn phù hợp (lịch học, lịch thi, kế hoạch đào tạo, phòng, phòng trống, giảng viên, ký hiệu) và quy đổi "hôm nay", "ngày mai", "tuần sau" thành ngày cụ thể.
4. Hệ thống xác định lớp: lấy tên lớp trong câu hỏi, hoặc lớp đã chọn, hoặc tra từ MSSV. Tên lớp được so khớp mờ (không phân biệt dấu, hoa thường).
5. Hệ thống truy vấn cơ sở dữ liệu lịch (SQL) theo lớp, ngày và học kỳ.
6. Mô hình ngôn ngữ trình bày kết quả (thường là bảng), chỉ dùng dữ liệu công cụ trả về.
7. Hệ thống ghi nhật ký và lưu hội thoại.

**Luồng thay thế**
- 4a. Sinh viên đưa MSSV thay vì lớp: hệ thống kiểm tra MSSV gồm đúng 10 chữ số, tra bảng sinh viên (dữ liệu giả lập) ra lớp rồi tiếp tục bước 5.
- 4b. Có nhiều lớp phù hợp với tên gõ vào: hệ thống liệt kê các lớp gợi ý và hỏi sinh viên chọn lớp nào.
- 4c. Câu hỏi nối tiếp ("còn ngày mai?"): hệ thống dùng lại lớp và ngữ cảnh của lượt trước.
- 5a. Hỏi theo phòng: trả các lớp được xếp vào phòng đó trong tuần; hỏi phòng trống: liệt kê phòng chưa có lớp nào xếp theo buổi (chỉ mang tính tham khảo).
- 5b. Hỏi theo giảng viên: khớp họ tên đầy đủ với tên viết tắt trong thời khóa biểu; nếu nhiều người trùng tên viết tắt thì liệt kê và cảnh báo.

**Luồng ngoại lệ**
- E1. MSSV không đủ 10 chữ số: thông báo "Vui lòng nhập MSSV gồm 10 chữ số."
- E2. MSSV không tồn tại: thông báo không tìm thấy sinh viên có MSSV đó.
- E3. Không có lớp nào khớp (đã tốt nghiệp hoặc chưa có lịch): thông báo không tìm thấy lớp trong dữ liệu năm học hiện tại.
- E4. Không có tiết học, lịch thi hoặc dữ liệu cho ngày được hỏi: thông báo rõ là không có trong dữ liệu.
- E5. Thiếu cả lớp lẫn MSSV: hệ thống hỏi lại tên lớp.
- E6. Lỗi, quá tải hoặc quá thời gian của mô hình: xử lý như UC01 (E3–E5).

**Yêu cầu đặc biệt, ghi chú**
- Không bịa dữ liệu: dữ liệu không có giờ bắt đầu/kết thúc của từng tiết thì chỉ nêu số tiết.
- Lịch phòng chỉ có theo tuần và buổi, phủ khoảng một nửa số lớp và chỉ học kỳ 1; phòng "chưa có lớp xếp" không bảo đảm là trống.
- MSSV là cơ sở dữ liệu giả lập (dữ liệu thật của trường chỉ có theo lớp).

### UC03. Duy trì ngữ cảnh và lịch sử hội thoại *(use case chính)*

| Mục | Nội dung |
|---|---|
| Mã Use Case | UC03 |
| Tác nhân | Sinh viên. |
| Mô tả | Hệ thống ghi nhớ nội dung hội thoại để hiểu câu hỏi nối tiếp, tự tóm tắt phần cũ khi hội thoại quá dài để không vượt giới hạn ngữ cảnh của mô hình, và lưu lịch sử gắn với trình duyệt của sinh viên, không yêu cầu đăng nhập. |

**Tiền điều kiện**
- Trình duyệt cho phép lưu dữ liệu cục bộ (localStorage).

**Hậu điều kiện**
- Lịch sử hội thoại được lưu và có thể mở lại ở lần truy cập sau trên cùng trình duyệt.

**Luồng sự kiện chính**
1. Lần đầu mở trang, trình duyệt tạo mã ẩn danh ngẫu nhiên (UUID), lưu cục bộ và gửi kèm mọi yêu cầu (tiêu đề X-Client-ID).
2. Sinh viên gửi câu hỏi. Hệ thống tạo cuộc trò chuyện mới (tiêu đề lấy từ câu hỏi đầu) hoặc dùng cuộc trò chuyện đang mở.
3. Hệ thống đưa bản tóm tắt (nếu có) và các lượt hội thoại gần nhất chưa tóm tắt (tối đa 20 tin) vào ngữ cảnh gửi mô hình để hiểu câu hỏi nối tiếp.
4. Hệ thống trả lời và lưu cả câu hỏi lẫn câu trả lời (kèm nguồn, TTFT).
5. Lần sau mở lại, giao diện liệt kê các cuộc trò chuyện và mở lại cuộc gần nhất.

**Luồng thay thế**
- 2a. Sinh viên chọn "Cuộc trò chuyện mới": ngữ cảnh bắt đầu lại từ đầu.
- 2b. Sinh viên chọn lại một cuộc trò chuyện cũ: hệ thống nạp lại nội dung và tiếp tục với ngữ cảnh đó.
- 2c. Sinh viên xóa một cuộc trò chuyện (có xác nhận): hệ thống xóa cuộc trò chuyện và các tin nhắn của nó.
- 3a. Máy chủ vừa khởi động lại: hệ thống dựng lại ngữ cảnh từ các tin nhắn đã lưu trong cơ sở dữ liệu.
- 3b. Hội thoại quá dài (hơn 20 tin chưa được tóm tắt): trước khi gửi câu hỏi mới, hệ thống tóm tắt phần cũ bằng một lượt gọi mô hình ngôn ngữ (cộng dồn với bản tóm tắt trước đó), lưu bản tóm tắt vào cuộc trò chuyện (cột summary, mốc summary_upto), giữ nguyên 8 tin gần nhất rồi đưa [bản tóm tắt + 8 tin gần nhất + câu hỏi mới] vào ngữ cảnh. Nếu tóm tắt bằng mô hình bị lỗi thì dùng tóm tắt cơ học (liệt kê các câu hỏi trước đó của sinh viên) để không mất ngữ cảnh.

**Luồng ngoại lệ**
- E1. Mã ẩn danh thiếu hoặc sai định dạng: từ chối yêu cầu (lỗi 400).
- E2. Mở hoặc xóa cuộc trò chuyện không thuộc mã ẩn danh của mình: trả "Không tìm thấy cuộc trò chuyện" (lỗi 404), bảo đảm cách ly giữa người dùng.
- E3. Sinh viên xóa dữ liệu trình duyệt: mã ẩn danh mất nên không còn truy cập được lịch sử cũ.

**Yêu cầu đặc biệt, ghi chú**
- Mã ẩn danh không chứa thông tin cá nhân.
- Lịch sử gắn với trình duyệt, không đồng bộ giữa các thiết bị.

### UC04. Đánh giá câu trả lời (thích / không thích) *(use case chính)*

| Mục | Nội dung |
|---|---|
| Mã Use Case | UC04 |
| Tác nhân | Sinh viên (Quản trị viên xem kết quả ở UC09). |
| Mô tả | Sau mỗi câu trả lời, sinh viên có thể bấm 👍 hoặc 👎. Các câu trả lời bị 👎 được đưa vào bảng Review để quản trị viên bổ sung dữ liệu. |

**Tiền điều kiện**
- Câu trả lời đã được tạo và ghi nhật ký (có mã nhật ký log_id).

**Hậu điều kiện**
- Đánh giá được lưu gắn với câu trả lời; mỗi câu trả lời chỉ có tối đa một đánh giá.

**Luồng sự kiện chính**
1. Sau câu trả lời, giao diện hiển thị nút 👍 và 👎.
2. Sinh viên bấm một nút.
3. Hệ thống ghi đánh giá (+1 hoặc −1) gắn với log_id của câu trả lời.
4. Giao diện đánh dấu nút đã chọn và hiển thị "Cảm ơn bạn!"

**Luồng thay thế**
- 3a. Đánh giá là 👎: câu hỏi và câu trả lời xuất hiện trong bảng Review ở trang quản trị (UC09).

**Luồng ngoại lệ**
- E1. Sinh viên đã đánh giá câu trả lời này: hệ thống không ghi thêm, thông báo "Bạn đã đánh giá câu này rồi" (ràng buộc duy nhất theo log_id).
- E2. Giá trị đánh giá không phải +1 hoặc −1: từ chối (lỗi 400).
- E3. Gửi quá 30 đánh giá trong 1 phút: từ chối (lỗi 429).

**Yêu cầu đặc biệt, ghi chú**
- Chỉ 1 đánh giá cho mỗi câu trả lời (đúng yêu cầu "1 feedback / 1 câu hỏi").

### UC05. Đăng nhập quản trị

| Mục | Nội dung |
|---|---|
| Mã Use Case | UC05 |
| Tác nhân | Quản trị viên. |
| Mô tả | Quản trị viên đăng nhập bằng tên đăng nhập và mật khẩu (bảng USER) để truy cập khu vực quản trị. Sinh viên không có tài khoản. |

**Tiền điều kiện**
- Đã có ít nhất một tài khoản quản trị trong bảng USER (tạo bằng lệnh tao_admin, hoặc tự tạo tài khoản "admin" từ biến ADMIN_PASSWORD trong tệp .env ở lần chạy đầu).

**Hậu điều kiện**
- Quản trị viên nhận phiên làm việc có hiệu lực 8 giờ và vào bảng điều khiển; thời điểm đăng nhập được ghi vào USER.last_login.

**Luồng sự kiện chính**
1. Quản trị viên mở trang /admin.
2. Nhập tên đăng nhập, mật khẩu và bấm Đăng nhập.
3. Hệ thống tìm tài khoản đang hoạt động (is_active) theo tên đăng nhập và so sánh mật khẩu với bản băm đã lưu (băm scrypt kèm muối ngẫu nhiên, so sánh an toàn về thời gian).
4. Hệ thống cấp một mã phiên ngẫu nhiên có hiệu lực 8 giờ, lưu trong bộ nhớ máy chủ cùng mã người dùng.
5. Hệ thống hiển thị bảng điều khiển và tên người đang đăng nhập.

**Luồng thay thế**
- 5a. Quản trị viên bấm Đăng xuất: trình duyệt xóa mã phiên và quay về màn hình đăng nhập.

**Luồng ngoại lệ**
- E1. Sai tên đăng nhập hoặc mật khẩu: thông báo "Sai tên đăng nhập hoặc mật khẩu" (lỗi 401), không tiết lộ tên đăng nhập có tồn tại hay không.
- E2. Thử sai quá 5 lần trong 5 phút từ một địa chỉ IP: tạm khóa (lỗi 429).
- E3. Chưa có tài khoản quản trị nào: thông báo hướng dẫn tạo tài khoản (lỗi 503).
- E4. Mã phiên hết hạn hoặc máy chủ đã khởi động lại: mọi thao tác trả lỗi 401 và quay về màn hình đăng nhập.

**Yêu cầu đặc biệt, ghi chú**
- Mật khẩu không bao giờ lưu dạng gốc, chỉ lưu bản băm.
- Mọi thao tác quản trị đều bắt buộc có phiên hợp lệ (các UC06–UC09 bao gồm UC05).

### UC06. Cập nhật tài liệu Sổ tay (Knowledge Base) *(use case chính)*

| Mục | Nội dung |
|---|---|
| Mã Use Case | UC06 |
| Tác nhân | Quản trị viên. |
| Mô tả | Quản trị viên tải lên tệp PDF dạng văn bản; hệ thống cắt đoạn, tạo embedding và thêm vào cơ sở tri thức. Tải lại cùng tiêu đề sẽ thay thế bản cũ. |

**Tiền điều kiện**
- Đã đăng nhập (UC05).
- Tệp PDF có lớp văn bản (không phải ảnh quét).

**Hậu điều kiện**
- Các đoạn của tài liệu được thêm vào ChromaDB; chatbot dùng được nội dung mới ngay.

**Luồng sự kiện chính**
1. Quản trị viên mở tab Sổ tay, chọn hoặc kéo thả tệp PDF.
2. Nhập tiêu đề tài liệu và bấm Xử lý.
3. Hệ thống kiểm tra tệp: kích thước không quá 20 MB, nội dung đúng là PDF, tiêu đề không rỗng.
4. Hệ thống trích văn bản từng trang.
5. Hệ thống cắt văn bản thành các đoạn theo Chương/Điều (mỗi đoạn không quá 900 ký tự).
6. Hệ thống tạo embedding, xóa các đoạn cũ cùng tiêu đề (nếu có) và nạp đoạn mới vào ChromaDB; lưu bản gốc vào thư mục uploads; ghi (hoặc cập nhật) bản ghi KB_DOCUMENT gồm tiêu đề, tên tệp, người tải lên (USER), thời điểm, số trang và số đoạn.
7. Hệ thống hiển thị số đoạn, số trang, tổng số đoạn trong cơ sở tri thức; danh sách tài liệu hiển thị cả người tải lên và thời điểm.

**Luồng thay thế**
- 7a. Quản trị viên xóa một tài liệu khỏi cơ sở tri thức (có xác nhận): hệ thống xóa toàn bộ đoạn của tài liệu đó.
- 1c. PDF dạng ảnh quét và quản trị viên tích chọn Cho phép OCR: hệ thống dựng ảnh từng trang rồi nhận dạng chữ (Tesseract cục bộ nếu máy có cài, không thì dùng mô hình Gemini đọc ảnh), sau đó tiếp tục từ bước 5; kết quả cho biết phương pháp OCR đã dùng. Tối đa 30 trang mỗi lần.
- 1a. Thông tin mới không ở dạng PDF: quản trị viên nhập đường dẫn một trang web (hệ thống tự lấy chữ) hoặc dán văn bản vào mục "Thêm từ trang web hoặc văn bản"; từ bước 5 luồng giống tải PDF. Chỉ chấp nhận địa chỉ http/https công cộng, trang không quá 3 MB.
- 1b. Nạp chương trình đào tạo của Khoa CNTT: chạy tập lệnh nap_cntt, hệ thống đọc trang cntt.caothang.edu.vn/dao-tao (mục tiêu, hướng chuyên môn, chuẩn đầu ra, học phần 6 học kỳ của 3 chương trình), viết thành các đoạn văn rồi nạp vào cơ sở tri thức; chạy lại khi Khoa cập nhật chương trình.

**Luồng ngoại lệ**
- E1. Tệp không phải PDF hợp lệ: từ chối (lỗi 400).
- E2. Tệp vượt 20 MB: từ chối (lỗi 413).
- E3. PDF dạng ảnh quét (văn bản trích được dưới 80 ký tự mỗi trang) và quản trị viên chưa chọn OCR: hệ thống từ chối, báo lỗi yêu cầu tải PDF chữ chuẩn hoặc tích chọn Cho phép OCR (lỗi 422).
- E3a. Đã chọn OCR nhưng PDF quá 30 trang: từ chối, yêu cầu tách tệp (lỗi 400). OCR vẫn không nhận dạng đủ chữ (ảnh mờ): báo lỗi (lỗi 422).
- E4. Thiếu tiêu đề: từ chối (lỗi 400).
- E5. Phiên hết hạn: lỗi 401, quay về đăng nhập.
- E6. Đường dẫn trỏ tới địa chỉ nội bộ hoặc không phải http/https: từ chối (lỗi 400). Trang không tải được hoặc không có nội dung chữ (ví dụ trang nạp bằng JavaScript): báo lỗi (lỗi 422).

**Yêu cầu đặc biệt, ghi chú**
- Việc xử lý nặng chạy ở luồng riêng để không chặn các yêu cầu khác.
- Tri thức mới chỉ là các đoạn thêm vào cơ sở dữ liệu vector và một dòng trong KB_DOCUMENT; không cần đổi cấu trúc cơ sở dữ liệu.

### UC07. Nạp dữ liệu lịch (thời khóa biểu, lịch thi, lịch đào tạo)

| Mục | Nội dung |
|---|---|
| Mã Use Case | UC07 |
| Tác nhân | Quản trị viên. |
| Mô tả | Quản trị viên cấu hình năm học, thay các tệp lịch và nạp lại cơ sở dữ liệu lịch khi sang học kỳ hoặc năm học mới. |

**Tiền điều kiện**
- Đã đăng nhập (UC05).
- Có đủ các tệp lịch cần thiết (10 tệp: thời khóa biểu Excel, thời khóa biểu K26 PDF, môn chung GDCT/Pháp luật học kỳ 1 và 2, lịch phòng, lịch thi, lịch đào tạo kèm danh mục ký hiệu).

**Hậu điều kiện**
- Cơ sở dữ liệu lịch được thay bằng dữ liệu mới; các phiên chat đang giữ ngữ cảnh cũ bị làm mới.

**Luồng sự kiện chính**
1. Quản trị viên mở tab Dữ liệu lịch.
2. Cập nhật năm học, thứ Hai đầu tiên của tuần 1 và ngày cuối học kỳ 1 rồi lưu.
3. Với mỗi tệp cần thay, bấm Thay file và chọn tệp đúng tên; hệ thống kiểm tra phần mở rộng (xls, xlsx, pdf), kích thước (không quá 30 MB) và dấu hiệu định dạng, rồi lưu vào thư mục nguồn.
4. Bấm Nạp lại dữ liệu lịch.
5. Hệ thống đọc từng tệp, làm phẳng dữ liệu và ghi vào một cơ sở dữ liệu tạm; khi thành công mới thay thế cơ sở dữ liệu cũ trong một bước.
6. Hệ thống xóa các phiên chat đang giữ ngữ cảnh cũ và hiển thị thống kê số lớp, số buổi học, số dòng lịch thi…

**Luồng thay thế**
- 3a. Tên tệp không trùng tên tệp hệ thống cần: tệp vẫn được lưu nhưng có cảnh báo là chưa được sử dụng.

**Luồng ngoại lệ**
- E1. Thiếu tệp: từ chối nạp, liệt kê tên các tệp còn thiếu (lỗi 400).
- E2. Tệp sai cấu trúc không đọc được: báo lỗi (lỗi 422) và dữ liệu cũ được giữ nguyên.
- E3. Ngày bắt đầu tuần 1 không phải thứ Hai, hoặc ngày cuối học kỳ 1 không sau tuần 1: từ chối lưu cấu hình (lỗi 400).
- E4. Đang có lần nạp khác chạy: từ chối (lỗi 409).
- E5. Tệp có định dạng sai hoặc quá lớn: từ chối (lỗi 400 hoặc 413).

**Yêu cầu đặc biệt, ghi chú**
- Việc nạp ghi vào tệp tạm rồi thay thế để máy chủ đang chạy không bị gián đoạn.

### UC08. Xem thống kê câu hỏi thường gặp

| Mục | Nội dung |
|---|---|
| Mã Use Case | UC08 |
| Tác nhân | Quản trị viên. |
| Mô tả | Quản trị viên xem bảng thống kê việc sử dụng chatbot để nắm câu hỏi thường gặp và chất lượng phục vụ. |

**Tiền điều kiện**
- Đã đăng nhập (UC05).

**Hậu điều kiện**
- Quản trị viên nắm được tình hình sử dụng.

**Luồng sự kiện chính**
1. Quản trị viên mở tab Thống kê.
2. Hệ thống tổng hợp từ nhật ký: tổng số câu hỏi, TTFT trung bình và p95, tỉ lệ hài lòng, số lượt 👎.
3. Hệ thống hiển thị các câu hỏi hay gặp nhất, số câu hỏi theo loại truy vấn (công cụ) và theo ngày.

**Luồng thay thế**
- 2a. Chưa có dữ liệu: hiển thị "Chưa có dữ liệu".

**Luồng ngoại lệ**
- E1. Phiên hết hạn: lỗi 401, quay về đăng nhập.

**Yêu cầu đặc biệt, ghi chú**
- Đáp ứng yêu cầu dashboard câu hỏi thường gặp (mức nên có).

### UC09. Xem Review (câu trả lời bị đánh giá chưa tốt)

| Mục | Nội dung |
|---|---|
| Mã Use Case | UC09 |
| Tác nhân | Quản trị viên. |
| Mô tả | Quản trị viên xem danh sách các câu trả lời bị sinh viên bấm 👎 để biết cần bổ sung hoặc sửa dữ liệu nào. |

**Tiền điều kiện**
- Đã đăng nhập (UC05).
- Đã có ít nhất một đánh giá 👎 (UC04).

**Hậu điều kiện**
- Quản trị viên biết các câu hỏi chatbot trả lời chưa tốt.

**Luồng sự kiện chính**
1. Quản trị viên mở tab Review.
2. Hệ thống liệt kê các câu trả lời bị 👎: thời gian, câu hỏi, nội dung câu trả lời của chatbot (rút gọn).
3. Quản trị viên dựa vào đó bổ sung tài liệu (UC06) hoặc dữ liệu lịch (UC07).

**Luồng thay thế**
- 2a. Chưa có đánh giá 👎: hiển thị "Chưa có đánh giá chưa tốt nào".

**Luồng ngoại lệ**
- E1. Phiên hết hạn: lỗi 401, quay về đăng nhập.

**Yêu cầu đặc biệt, ghi chú**
- Mỗi câu trả lời xuất hiện tối đa một lần trong bảng Review (do ràng buộc 1 đánh giá cho mỗi câu trả lời).

### UC10. Huấn luyện và đánh giá bộ phân loại ý định

| Mục | Nội dung |
|---|---|
| Mã Use Case | UC10 |
| Tác nhân | Quản trị viên. |
| Mô tả | Quản trị viên huấn luyện lại mô hình học máy phân loại ý định từ tập câu hỏi có nhãn, xem độ chính xác trên tập kiểm tra và thử dự đoán một câu bất kỳ. Mô hình này giúp chatbot chọn đúng đường xử lý cho từng câu hỏi (quy chế dùng RAG, lịch/phòng/giảng viên dùng công cụ SQL, ngoài phạm vi thì từ chối). |

**Tiền điều kiện**
- Đã đăng nhập (UC05).
- Có tệp dữ liệu huấn luyện train.csv và kiểm tra test.csv (cột text, label) trong thư mục data/intent.

**Hậu điều kiện**
- Mô hình mới và kết quả đánh giá được lưu và áp dụng ngay cho chatbot, không cần khởi động lại.

**Luồng sự kiện chính**
1. Quản trị viên mở tab Ý định (AI); hệ thống hiển thị kết quả lần huấn luyện gần nhất: độ chính xác, F1, bảng theo từng ý định và các câu đoán sai.
2. Quản trị viên bấm Huấn luyện lại.
3. Hệ thống đọc tập huấn luyện, chuẩn hóa văn bản (chữ thường, bỏ dấu tiếng Việt), vector hóa bằng TF-IDF (n-gram ký tự 2–5 và từ 1–2) rồi huấn luyện mô hình hồi quy logistic cho ra xác suất từng ý định.
4. Hệ thống đo độ chính xác kiểm tra chéo 5 lần trên tập huấn luyện và độ chính xác, precision, recall, F1 trên tập kiểm tra viết tay riêng (mô hình chưa từng thấy).
5. Hệ thống lưu mô hình và kết quả, áp dụng ngay, rồi hiển thị kết quả mới.

**Luồng thay thế**
- 5a. Quản trị viên nhập một câu bất kỳ vào ô Thử dự đoán: hệ thống hiển thị ý định, xác suất và ba khả năng cao nhất.

**Luồng ngoại lệ**
- E1. Thiếu tệp dữ liệu huấn luyện hoặc kiểm tra: từ chối và hướng dẫn tạo dữ liệu (lỗi 400).
- E2. Huấn luyện thất bại: báo lỗi (lỗi 422), mô hình cũ được giữ nguyên.
- E3. Đang có lần huấn luyện khác chạy: từ chối (lỗi 409).
- E4. Chưa có mô hình khi thử dự đoán: thông báo cần huấn luyện trước (lỗi 404).
- E5. Phiên hết hạn: lỗi 401, quay về đăng nhập.

**Yêu cầu đặc biệt, ghi chú**
- Ngưỡng sử dụng: xác suất từ 0,5 trở lên thì tin kết quả; ý định ngoài phạm vi cần từ 0,75 mới từ chối; dưới 0,5 thì dùng quy tắc từ khóa dự phòng.
- Tập kiểm tra tách biệt hoàn toàn với tập huấn luyện để số đo phản ánh đúng khả năng với câu hỏi mới.
