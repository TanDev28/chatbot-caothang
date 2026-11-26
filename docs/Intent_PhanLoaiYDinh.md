# Bộ phân loại ý định (Intent Classifier)

*Báo cáo sinh tự động từ kết quả huấn luyện lúc 2026-11-19 09:19. Chạy lại `python scripts/xuat_bao_cao_intent.py` sau khi huấn luyện lại.*

## 1. Bộ phân loại ý định là gì và để làm gì

Mỗi câu hỏi của sinh viên có một **ý định**: hỏi quy chế, hỏi lịch học, hỏi phòng… Chatbot cần biết ý định để chọn đường xử lý đúng:

- Hỏi quy chế: tìm đoạn liên quan trong Sổ tay (RAG), rồi nhờ Gemini viết câu trả lời (chỉ 1 lượt gọi, nhanh).
- Hỏi lịch, phòng, giảng viên: gọi công cụ truy vấn SQL để lấy dữ liệu chính xác.
- Ngoài phạm vi (thời tiết, kể chuyện cười…): từ chối ngay, **không tốn lượt gọi Gemini** (tiết kiệm hạn mức và thời gian).

Trước đây việc này làm bằng quy tắc từ khóa viết tay (thấy chữ "lịch", "phòng" thì tra lịch), dễ sai. Giờ dùng **mô hình học máy học từ ví dụ**. Đây là phần **huấn luyện mô hình thật** của đồ án (khác với Gemini và bge-m3 là các mô hình có sẵn, không huấn luyện lại).

## 2. Dữ liệu

| Nhãn | Tên | Đường xử lý | Mẫu huấn luyện | Mẫu kiểm tra |
|---|---|---|---|---|
| `chao_hoi` | Chào hỏi | Gemini trả lời trực tiếp | 19 | 10 |
| `chuong_trinh` | Chương trình đào tạo CNTT | RAG: tìm đoạn chương trình đào tạo rồi gọi Gemini 1 lần | 64 | 14 |
| `giang_vien` | Giảng viên | Công cụ SQL (giảng viên) | 42 | 14 |
| `ke_hoach` | Kế hoạch đào tạo | Công cụ SQL (kế hoạch đào tạo) | 39 | 14 |
| `ky_hieu` | Ký hiệu, viết tắt | Công cụ tra ký hiệu | 34 | 14 |
| `lich_hoc` | Lịch học | Công cụ SQL (lich_hoc) | 57 | 14 |
| `lich_thi` | Lịch thi | Công cụ SQL (lich_thi) | 40 | 14 |
| `ngoai_pham_vi` | Ngoài phạm vi | Từ chối ngay nếu xác suất ≥ 0,75 (không gọi Gemini) | 29 | 14 |
| `phong` | Phòng học | Công cụ SQL (phòng, phòng trống) | 29 | 14 |
| `so_tay` | Hỏi quy chế (Sổ tay) | RAG: tìm đoạn Sổ tay rồi gọi Gemini 1 lần | 46 | 14 |
| | **Tổng** | | **399** | **136** |

- **Tập huấn luyện** (`data/intent/train.csv`): sinh từ các mẫu câu và điền chỗ trống (tên lớp, phòng, giảng viên, ký hiệu…), kèm một số câu viết tay. Có cả câu **không dấu** và gõ tắt, vì sinh viên hay gõ như vậy.
- **Tập kiểm tra** (`data/intent/test.csv`): **viết tay riêng**, cách diễn đạt khác tập huấn luyện, **mô hình chưa từng thấy**, không câu nào trùng với tập huấn luyện. Độ chính xác báo cáo là độ chính xác trên tập này.

## 3. Phương pháp

1. **Chuẩn hóa**: chữ thường, bỏ dấu tiếng Việt, gộp khoảng trắng (để "lịch thi" và "lich thi" như nhau).
2. **Biến câu thành vector** bằng TF-IDF trên n-gram ký tự (2 đến 5 ký tự) kết hợp n-gram từ (1 đến 2 từ). n-gram ký tự giúp chịu được lỗi gõ và thiếu dấu.
3. **Hồi quy logistic** (Logistic Regression, C = 20, cân bằng trọng số lớp) học ánh xạ vector → nhãn và cho ra **xác suất** từng nhãn.
4. **Cách dùng xác suất** khi chạy thật:
   - xác suất ≥ 0,5: tin kết quả để chọn đường xử lý;
   - ý định ngoài phạm vi cần ≥ 0,75 mới từ chối ngay;
   - xác suất < 0,5: quay về quy tắc từ khóa dự phòng;
   - câu nối tiếp ngắn ngay sau một câu hỏi lịch mà xác suất < 0,6: vẫn đi đường lịch.

Vì sao chọn mô hình này: dữ liệu nhỏ (vài trăm câu), huấn luyện mất vài giây trên laptop, giải thích được (xem được từ nào ảnh hưởng), cho xác suất để đặt ngưỡng, không cần GPU.

## 4. Kết quả

| Chỉ số | Giá trị |
|---|---|
| Độ chính xác trên tập kiểm tra | **96.3%** (136 câu) |
| F1 macro (trung bình các nhãn) | **0.963** |
| Độ chính xác kiểm tra chéo 5 lần trên tập huấn luyện | 90.7% |

### Theo từng ý định (tập kiểm tra)

| Ý định | Precision | Recall | F1 | Số mẫu |
|---|---|---|---|---|
| Chào hỏi | 1.0 | 0.9 | 0.947 | 10 |
| Chương trình đào tạo CNTT | 1.0 | 0.929 | 0.963 | 14 |
| Giảng viên | 1.0 | 1.0 | 1.0 | 14 |
| Kế hoạch đào tạo | 1.0 | 0.929 | 0.963 | 14 |
| Ký hiệu, viết tắt | 1.0 | 1.0 | 1.0 | 14 |
| Lịch học | 0.824 | 1.0 | 0.903 | 14 |
| Lịch thi | 1.0 | 1.0 | 1.0 | 14 |
| Ngoài phạm vi | 0.923 | 0.857 | 0.889 | 14 |
| Phòng học | 1.0 | 1.0 | 1.0 | 14 |
| Hỏi quy chế (Sổ tay) | 0.933 | 1.0 | 0.966 | 14 |

### Theo ngưỡng tin cậy

| Chỉ nhận dự đoán có xác suất ≥ | Tỉ lệ câu được nhận | Độ chính xác trong số được nhận |
|---|---|---|
| 0.4 | 97% | 97.7% |
| 0.5 | 94% | 98.4% |
| 0.6 | 88% | 99.2% |
| 0.7 | 83% | 99.1% |
| 0.8 | 75% | 100.0% |

### Ma trận nhầm lẫn (hàng: nhãn thật, cột: nhãn đoán)

| thật \ đoán | chao_hoi | chuong_trinh | giang_vien | ke_hoach | ky_hieu | lich_hoc | lich_thi | ngoai_pham_vi | phong | so_tay |
|---|---|---|---|---|---|---|---|---|---|---|
| **chao_hoi** | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| **chuong_trinh** | 0 | 13 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| **giang_vien** | 0 | 0 | 14 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **ke_hoach** | 0 | 0 | 0 | 13 | 0 | 1 | 0 | 0 | 0 | 0 |
| **ky_hieu** | 0 | 0 | 0 | 0 | 14 | 0 | 0 | 0 | 0 | 0 |
| **lich_hoc** | 0 | 0 | 0 | 0 | 0 | 14 | 0 | 0 | 0 | 0 |
| **lich_thi** | 0 | 0 | 0 | 0 | 0 | 0 | 14 | 0 | 0 | 0 |
| **ngoai_pham_vi** | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 12 | 0 | 1 |
| **phong** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 14 | 0 |
| **so_tay** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 14 |

### Các câu đoán sai (5)

| Câu hỏi | Nhãn thật | Đoán | Xác suất |
|---|---|---|---|
| kỳ 4 cntt học gì | chuong_trinh | lich_hoc | 0.44 |
| lớp mình có đợt tự học nào không | ke_hoach | lich_hoc | 0.29 |
| hướng dẫn mình cách dùng với | chao_hoi | ngoai_pham_vi | 0.31 |
| thời tiết ngày mai ở sài gòn | ngoai_pham_vi | lich_hoc | 0.72 |
| làm sao để giảm cân nhanh | ngoai_pham_vi | so_tay | 0.53 |

Các nhầm lẫn kiểu "câu ngoài phạm vi nhưng chứa chữ ngày mai bị đoán thành lịch học" không gây hại: câu đó vẫn đi tiếp tới Gemini, và Gemini có quy tắc từ chối câu ngoài chủ đề. Mô hình là **lớp lọc thứ nhất**, không phải lớp bảo vệ duy nhất.

## 5. Hạn chế (cần nói thật khi báo cáo)

- Tập kiểm tra **do chính nhóm viết** (136 câu) nên số đo có thể cao hơn thực tế. Cách làm chắc hơn: lấy câu hỏi thật của sinh viên từ nhật ký (`chat_log`) để kiểm tra.
- Tập huấn luyện sinh từ mẫu câu nên các câu khá giống nhau; vì vậy độ chính xác kiểm tra chéo trên tập huấn luyện (thấp hơn) và độ chính xác trên tập kiểm tra riêng cần đọc cùng nhau.
- Mô hình dựa vào từ ngữ, chưa hiểu sâu ngữ nghĩa; câu rất ngắn hoặc mơ hồ ("còn thứ bảy thì sao") dựa nhiều vào ngữ cảnh hội thoại.
- Chưa có độ đo thời gian trả lời của riêng mô hình, nhưng dự đoán chỉ mất vài mili-giây (không đáng kể so với lượt gọi Gemini).

## 6. Cách chạy và mở rộng

```bash
python scripts/intent_data.py     # sinh lại train.csv và test.csv
python scripts/intent.py          # huấn luyện, in kết quả, lưu data/intent/model.joblib và metrics.json
python scripts/xuat_bao_cao_intent.py   # cập nhật báo cáo này
```

- Cũng có thể huấn luyện lại và thử dự đoán trong trang quản trị, tab **Ý định (AI)**.
- Muốn cải thiện: thêm câu hỏi thật vào `train.csv` (ưu tiên các câu mô hình đoán sai) rồi huấn luyện lại; giữ `test.csv` cố định để so sánh công bằng giữa các lần.
- Tệp lưu: `data/intent/train.csv`, `test.csv`, `model.joblib` (mô hình), `metrics.json` (kết quả).

## 7. Gợi ý trả lời khi thầy hỏi

- *Hệ thống có huấn luyện mô hình không?* Có bộ phân loại ý định tự huấn luyện (TF-IDF + hồi quy logistic). Gemini và bge-m3 là mô hình có sẵn dùng theo kiến trúc RAG.
- *Vì sao không huấn luyện lại LLM?* Tốn GPU và dữ liệu, tri thức của trường thay đổi mỗi học kỳ; RAG chỉ cần cập nhật tài liệu.
- *Đánh giá thế nào?* Tách tập huấn luyện và tập kiểm tra riêng, báo cáo độ chính xác, F1 từng ý định, ma trận nhầm lẫn và các câu đoán sai.

## 8. So sánh với các phương án khác (chạy `python scripts/so_sanh_intent.py`)

### A. Thuật toán (cùng đặc trưng TF-IDF)

| Thuật toán | Độ chính xác | F1 macro |
|---|---|---|
| Hồi quy logistic (hiện dùng) | 96.3% | 0.963 |
| SVM tuyến tính | 97.1% | 0.969 |
| Naive Bayes (Complement) | 93.4% | 0.932 |
| Rừng ngẫu nhiên (200 cây) | 89.0% | 0.892 |

SVM tuyến tính nhỉnh hơn một chút nhưng không cho xác suất; hồi quy logistic cho xác suất nên đặt được ngưỡng tin cậy (0,5 và 0,75), là lý do chọn.

### B. Đặc trưng (cùng hồi quy logistic)

| Đặc trưng | Độ chính xác | F1 macro |
|---|---|---|
| Ký tự 2-5 + từ 1-2 (hiện dùng) | 96.3% | 0.963 |
| Chỉ n-gram ký tự | 96.3% | 0.963 |
| Chỉ n-gram từ | 96.3% | 0.961 |
| Ký tự + từ, KHÔNG bỏ dấu | 96.3% | 0.961 |

### C. Baseline

| Phương pháp | Độ chính xác |
|---|---|
| Quy tắc từ khóa cũ (chỉ phân biệt RAG / không RAG) | 72.8% |
| Mô hình hiện dùng, cùng bài toán nhị phân RAG / không RAG | 98.5% |
| Luôn đoán lớp phổ biến nhất (chuong_trinh) | 10.3% |
| Đoán ngẫu nhiên đều 10 lớp | 10.0% |

### D. Đường cong học

| Tỉ lệ dữ liệu | Số mẫu | Độ chính xác |
|---|---|---|
| 10% | 39 | 59.4% ± 3.2% |
| 20% | 79 | 74.4% ± 1.3% |
| 30% | 119 | 82.2% ± 2.2% |
| 50% | 199 | 91.3% ± 1.8% |
| 75% | 299 | 94.4% ± 1.3% |
| 100% | 399 | 96.3% ± 0.0% |

Độ chính xác tăng đều theo lượng dữ liệu và chưa bão hòa hẳn, nghĩa là thêm câu hỏi thật vào `train.csv` sẽ còn cải thiện tiếp.
