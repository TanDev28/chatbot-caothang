# Hướng dẫn khảo sát người dùng thật (khoảng 1 buổi, 8–10 bạn)

**Vì sao nên làm:** đây là điểm hội đồng thường hỏi ("đã thử với sinh viên thật chưa?"). Kết quả cho bạn (1) số liệu mức độ hài lòng, (2) câu hỏi thật để huấn luyện lại bộ phân loại ý định và kiểm thử, (3) các lỗi mà bạn không tự nghĩ ra. Không cần làm lớn: 8–10 bạn, mỗi bạn 10 phút, là đủ để báo cáo trung thực ở mức "khảo sát thử nghiệm".

## 1. Chuẩn bị

- Chạy server, mở bằng điện thoại hoặc máy của người thử (cùng mạng: dùng địa chỉ IP máy bạn, ví dụ `http://192.168.x.x:8000`; chạy `uvicorn server:app --host 0.0.0.0 --port 8000`).
- Dặn người thử: **không dùng thông tin cá nhân thật**; mỗi câu trả lời hãy bấm 👍 hoặc 👎.
- Không hướng dẫn trước cách hỏi (để thu câu hỏi tự nhiên).

## 2. Kịch bản cho mỗi người (10 phút)

1. Hỏi **tự do 3 câu** về điều bạn thực sự muốn biết ở trường.
2. Làm **5 nhiệm vụ** (ghi lại có hoàn thành được không, mất bao lâu):

| # | Nhiệm vụ |
|---|---|
| 1 | Tìm xem sinh viên nộp học phí bằng cách nào |
| 2 | Tìm xem lớp của bạn khi nào đi thực tập (hoặc lịch học ngày mai) |
| 3 | Tìm điều kiện để được học bổng khuyến khích học tập |
| 4 | Xem ngành CNTT học kỳ 3 có những môn gì |
| 5 | Thử hỏi một câu mà bạn nghĩ chatbot sẽ không trả lời được |

3. Điền phiếu SUS bên dưới (1 phút).

## 3. Phiếu SUS (System Usability Scale) bản tiếng Việt

Mỗi câu chọn từ **1 (hoàn toàn không đồng ý)** đến **5 (hoàn toàn đồng ý)**.

1. Tôi nghĩ tôi sẽ muốn dùng chatbot này thường xuyên.
2. Tôi thấy chatbot phức tạp không cần thiết.
3. Tôi thấy chatbot dễ sử dụng.
4. Tôi nghĩ tôi cần người hỗ trợ kỹ thuật để dùng được chatbot này.
5. Tôi thấy các chức năng của chatbot được tích hợp tốt.
6. Tôi thấy chatbot có quá nhiều điểm không nhất quán.
7. Tôi nghĩ hầu hết mọi người sẽ học cách dùng chatbot này rất nhanh.
8. Tôi thấy chatbot rất rườm rà khi sử dụng.
9. Tôi cảm thấy rất tự tin khi dùng chatbot.
10. Tôi cần học rất nhiều thứ trước khi có thể dùng chatbot này.

**Cách tính điểm SUS cho mỗi người:** câu lẻ (1, 3, 5, 7, 9): lấy (điểm − 1); câu chẵn (2, 4, 6, 8, 10): lấy (5 − điểm); cộng 10 con số lại rồi **nhân 2,5** (ra thang 0–100). Điểm trung bình của tất cả người thử: dưới 50 là kém, khoảng 68 là trung bình, trên 80 là rất tốt.

Thêm 3 câu hỏi mở: *Điều gì làm bạn hài lòng nhất? Điều gì làm bạn khó chịu nhất? Bạn muốn chatbot trả lời thêm điều gì?*

## 4. Thu và phân tích dữ liệu

1. Xuất câu hỏi thật và phản hồi:

```bash
python scripts/xuat_nhat_ky.py
```

   Tệp `data/nhat_ky_cau_hoi.csv` gồm câu hỏi, công cụ đã gọi, đánh giá 👍/👎 và ý định mô hình đoán. Điền cột `nhan_dung` bằng ý định đúng (so_tay, chuong_trinh, lich_hoc, lich_thi, ke_hoach, phong, giang_vien, ky_hieu, chao_hoi, ngoai_pham_vi).
2. Báo cáo các con số: số người thử, điểm SUS trung bình, tỉ lệ hoàn thành từng nhiệm vụ, tỉ lệ 👍, các câu 👎.
3. **Cải tiến sau khảo sát:** thêm các câu đã gắn nhãn vào `data/intent/train.csv`, bấm Huấn luyện lại ở trang admin; thêm tài liệu còn thiếu (nếu người thử hỏi điều chưa có dữ liệu). Báo cáo "trước và sau" nếu đo lại được.

## 5. Cách ghi vào báo cáo (trung thực)

"Nhóm tiến hành khảo sát thử nghiệm với N sinh viên (không đại diện thống kê). Điểm SUS trung bình là X; Y% nhiệm vụ hoàn thành; Z% câu trả lời được đánh giá tốt. Các câu hỏi thật thu được được dùng để bổ sung dữ liệu huấn luyện bộ phân loại ý định." Không khẳng định kết quả đại diện cho toàn trường.
