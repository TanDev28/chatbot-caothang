### Vòng lặp đánh giá → cải tiến (lần chạy đầu và sau khi sửa)

Lần chạy đầu tiên (trước khi sửa) đạt **110/122 = 90,2%**. Phân tích 12 câu trượt cho thấy nguyên nhân thuộc nhiều loại khác nhau, và nhóm xử lý từng loại:

| Câu trượt | Nguyên nhân thật | Loại | Cách xử lý |
|---|---|---|---|
| 4 câu "môn X mấy tín chỉ" (chương trình đào tạo) | Đoạn cả học kỳ quá dài làm loãng vector nên đoạn đúng bị đẩy xuống hạng 6 | **Lỗi hệ thống** | Thêm mỗi học phần một đoạn nhỏ (nâng số đoạn của chương trình đào tạo); truy xuất chương trình đào tạo đạt nguồn@1 = 100% |
| `@3` là gì? | Hàm chuẩn hóa tên xóa ký tự `@` nên ký hiệu đặc biệt không tra được | **Lỗi lập trình** | Tra thẳng theo khóa ký hiệu trước khi chuẩn hóa |
| 4 câu "khi nào thực tập" | Đáp án chuẩn chỉ chấp nhận đợt đã qua, trong khi chatbot đúng khi nêu các đợt sắp tới | **Lỗi bộ kiểm thử** | Chấp nhận ngày bắt đầu của bất kỳ đợt thực tập nào của lớp |
| Số điện thoại cứu hỏa | Chatbot viết "(028) 3821 5250", từ khóa là "38215250" | **Lỗi cách chấm** | So số theo chữ số, bỏ khoảng trắng và dấu |
| Số điện thoại thư viện | Chính Sổ tay ghi hai số khác nhau ở hai nơi; chatbot trích đúng một nơi | **Dữ liệu nguồn mâu thuẫn** | Chấp nhận cả hai số, ghi chú mâu thuẫn |
| (Phát hiện khi chạy lại bộ kiểm thử) quá thời gian chờ Gemini làm chương trình dừng đột ngột | Thư viện của SDK ném lỗi `httpx2.ReadTimeout`, còn mã chỉ bắt lỗi của `httpx` nên cơ chế thử lại và đổi model không chạy | **Lỗi lập trình** | Bắt lỗi mạng của cả hai thư viện (`LOI_MANG`) để cơ chế thử lại hoạt động |
| Ngày Phòng Công tác Chính trị tiếp sinh viên | Truy xuất đúng tài liệu nhưng mô hình ngôn ngữ bỏ sót dòng chứa lịch | **Lỗi sinh câu trả lời (còn tồn tại)** | Giữ nguyên là điểm yếu đã biết |

Ngoài ra bộ đánh giá còn phát hiện hai điểm yếu ở mức truy xuất: mô hình vector kém với tiếng Việt không dấu (xử lý bằng khôi phục dấu) và ngưỡng khoảng cách 0,55 để lọt nhiều đoạn lạc đề mà không tăng độ phủ (hạ xuống 0,50).

**Lưu ý trung thực:** hai loại sửa "đáp án chuẩn" và "cách chấm" được thực hiện sau khi xem kết quả. Cả hai đều là lỗi rõ ràng của bộ kiểm thử (đáp án chỉ chấp nhận đợt đã qua; so sánh số điện thoại theo định dạng chuỗi), không phải hạ chuẩn để tăng điểm, và được ghi lại ở đây để minh bạch.

### Điều số liệu cho thấy

- **Truy xuất là khâu mạnh nhất:** tài liệu đúng nằm trong 5 đoạn đầu ở hầu hết các câu quy chế và chương trình đào tạo; vì vậy phần lớn lỗi nếu có đến từ khâu sinh câu trả lời hoặc cách chấm, không phải khâu tìm kiếm.
- **Mỗi loại dữ liệu dùng đúng công cụ:** các câu lịch, phòng, giảng viên có đáp án lấy từ chính cơ sở dữ liệu nên chỉ trượt khi mô hình ngôn ngữ chọn sai công cụ hoặc diễn đạt khác từ khóa chuẩn.
- **Đánh giá giúp phát hiện và sửa lỗi thật:** bộ kiểm thử cho thấy mô hình vector kém với tiếng Việt không dấu, dẫn tới bước khôi phục dấu bằng Gemini trước khi truy xuất câu không dấu; và cho thấy ngưỡng khoảng cách 0,55 cũ để lọt nhiều đoạn lạc đề mà không tăng độ phủ, nên được hạ xuống 0,50.
- **Bộ phân loại ý định thắng baseline rõ rệt:** quy tắc từ khóa cũ chỉ đạt 72,8% ở bài toán rút gọn, mô hình học máy đạt 98,5%; và đường cong học còn tăng nên thêm dữ liệu thật sẽ cải thiện tiếp.

### Hạn chế của việc đánh giá (cần nói thật khi bảo vệ)

1. **Bộ kiểm thử do nhóm xây.** Câu quy chế được viết từ chính tài liệu nên có thể dễ hơn câu hỏi thật của sinh viên; chưa có khảo sát người dùng thật. Cách khắc phục: dùng nhật ký câu hỏi thật sau khi triển khai thử.
2. **Chấm bằng từ khóa.** Minh bạch và lặp lại được, nhưng có thể chấm trượt câu trả lời đúng nhưng diễn đạt khác (âm tính giả) hoặc chấm đạt câu có từ khóa nhưng sai ngữ cảnh (dương tính giả). Vì thế mục 7 liệt kê toàn bộ câu chưa đạt để xem lại thủ công.
3. **Một lần chạy.** Mô hình ngôn ngữ có tính ngẫu nhiên (nhiệt độ 0,2) nên kết quả có thể dao động vài phần trăm giữa các lần chạy.
4. **Câu lịch gắn với ngày cố định** (16–20/11/2026) và dữ liệu hiện có; đáp án chuẩn lấy trực tiếp từ cơ sở dữ liệu, nên kết quả đo khả năng gọi đúng công cụ và trình bày, không đo độ đúng của dữ liệu gốc.
5. **Thời gian phản hồi đo trên mạng và máy của nhóm**, dùng Gemini bản miễn phí; môi trường khác sẽ cho số khác.
6. **Nhóm tấn công chỉ có 15 câu**, đủ để minh họa các lớp phòng vệ nhưng không đủ kết luận về mọi kiểu tấn công; không có bảo đảm tuyệt đối.
7. **Bộ phân loại ý định:** tập huấn luyện sinh từ mẫu câu nên các câu khá giống nhau; tập kiểm tra do nhóm viết tay nên có thể thiên lệch (xem `Intent_PhanLoaiYDinh.md`).
8. **Bộ kiểm thử vừa dùng để tìm lỗi vừa dùng để báo cáo kết quả.** Sau khi sửa các lỗi tìm được, kết quả cuối được đo lại trên cùng bộ câu hỏi, nên có thể lạc quan hơn so với câu hỏi mới. Để kiểm chứng khách quan cần một bộ kiểm thử mới chưa từng dùng để chỉnh hệ thống, ví dụ câu hỏi thật từ khảo sát sinh viên (xem `HuongDan_KhaoSat_NguoiDung.md`).
