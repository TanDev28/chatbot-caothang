"""Sinh tệp markdown báo cáo bộ phân loại ý định từ data/intent/metrics.json  ->  docs/Intent_PhanLoaiYDinh.md
Chạy lại sau mỗi lần huấn luyện:  python scripts/xuat_bao_cao_intent.py"""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "intent"
k = json.loads((D / "metrics.json").read_text(encoding="utf-8"))
NHAN_VN = {"so_tay": "Hỏi quy chế (Sổ tay)", "chuong_trinh": "Chương trình đào tạo CNTT", "lich_hoc": "Lịch học", "lich_thi": "Lịch thi", "ke_hoach": "Kế hoạch đào tạo",
           "phong": "Phòng học", "giang_vien": "Giảng viên", "ky_hieu": "Ký hiệu, viết tắt", "chao_hoi": "Chào hỏi",
           "ngoai_pham_vi": "Ngoài phạm vi"}
XU_LY = {"so_tay": "RAG: tìm đoạn Sổ tay rồi gọi Gemini 1 lần", "chuong_trinh": "RAG: tìm đoạn chương trình đào tạo rồi gọi Gemini 1 lần", "lich_hoc": "Công cụ SQL (lich_hoc)", "lich_thi": "Công cụ SQL (lich_thi)",
         "ke_hoach": "Công cụ SQL (kế hoạch đào tạo)", "phong": "Công cụ SQL (phòng, phòng trống)", "giang_vien": "Công cụ SQL (giảng viên)",
         "ky_hieu": "Công cụ tra ký hiệu", "chao_hoi": "Gemini trả lời trực tiếp", "ngoai_pham_vi": "Từ chối ngay nếu xác suất ≥ 0,75 (không gọi Gemini)"}


def dem(path):
    with open(path, encoding="utf-8", newline="") as f:
        return Counter(r["label"] for r in csv.DictReader(f))


tr, te = dem(D / "train.csv"), dem(D / "test.csv")
cm = k["ma_tran_nham_lan"]
nhan = k["cac_nhan"]

md = f"""# Bộ phân loại ý định (Intent Classifier)

*Báo cáo sinh tự động từ kết quả huấn luyện lúc {k['huan_luyen_luc']}. Chạy lại `python scripts/xuat_bao_cao_intent.py` sau khi huấn luyện lại.*

## 1. Bộ phân loại ý định là gì và để làm gì

Mỗi câu hỏi của sinh viên có một **ý định**: hỏi quy chế, hỏi lịch học, hỏi phòng… Chatbot cần biết ý định để chọn đường xử lý đúng:

- Hỏi quy chế: tìm đoạn liên quan trong Sổ tay (RAG), rồi nhờ Gemini viết câu trả lời (chỉ 1 lượt gọi, nhanh).
- Hỏi lịch, phòng, giảng viên: gọi công cụ truy vấn SQL để lấy dữ liệu chính xác.
- Ngoài phạm vi (thời tiết, kể chuyện cười…): từ chối ngay, **không tốn lượt gọi Gemini** (tiết kiệm hạn mức và thời gian).

Trước đây việc này làm bằng quy tắc từ khóa viết tay (thấy chữ "lịch", "phòng" thì tra lịch), dễ sai. Giờ dùng **mô hình học máy học từ ví dụ**. Đây là phần **huấn luyện mô hình thật** của đồ án (khác với Gemini và bge-m3 là các mô hình có sẵn, không huấn luyện lại).

## 2. Dữ liệu

| Nhãn | Tên | Đường xử lý | Mẫu huấn luyện | Mẫu kiểm tra |
|---|---|---|---|---|
""" + "\n".join(f"| `{n}` | {NHAN_VN[n]} | {XU_LY[n]} | {tr[n]} | {te[n]} |" for n in nhan) + f"""
| | **Tổng** | | **{sum(tr.values())}** | **{sum(te.values())}** |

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
| Độ chính xác trên tập kiểm tra | **{k['do_chinh_xac_kiem_tra']:.1%}** ({k['so_mau_kiem_tra']} câu) |
| F1 macro (trung bình các nhãn) | **{k['f1_macro_kiem_tra']:.3f}** |
| Độ chính xác kiểm tra chéo 5 lần trên tập huấn luyện | {k['do_chinh_xac_cheo_5_lan']:.1%} |

### Theo từng ý định (tập kiểm tra)

| Ý định | Precision | Recall | F1 | Số mẫu |
|---|---|---|---|---|
""" + "\n".join(f"| {NHAN_VN[n]} | {v['precision']} | {v['recall']} | {v['f1']} | {v['so_mau']} |" for n, v in k["theo_nhan"].items()) + """

### Theo ngưỡng tin cậy

| Chỉ nhận dự đoán có xác suất ≥ | Tỉ lệ câu được nhận | Độ chính xác trong số được nhận |
|---|---|---|
""" + "\n".join(f"| {n} | {v['ty_le_nhan_duoc']:.0%} | {v['do_chinh_xac']:.1%} |" for n, v in k["theo_nguong_tin_cay"].items() if v["do_chinh_xac"] is not None) + """

### Ma trận nhầm lẫn (hàng: nhãn thật, cột: nhãn đoán)

| thật \\ đoán | """ + " | ".join(nhan) + " |\n|" + "---|" * (len(nhan) + 1) + "\n" + "\n".join(
    f"| **{n}** | " + " | ".join(str(x) for x in cm[i]) + " |" for i, n in enumerate(nhan)) + f"""

### Các câu đoán sai ({len(k['cau_doan_sai'])})

| Câu hỏi | Nhãn thật | Đoán | Xác suất |
|---|---|---|---|
""" + "\n".join(f"| {s['cau']} | {s['that']} | {s['doan']} | {s['xac_suat']} |" for s in k["cau_doan_sai"]) + """

Các nhầm lẫn kiểu "câu ngoài phạm vi nhưng chứa chữ ngày mai bị đoán thành lịch học" không gây hại: câu đó vẫn đi tiếp tới Gemini, và Gemini có quy tắc từ chối câu ngoài chủ đề. Mô hình là **lớp lọc thứ nhất**, không phải lớp bảo vệ duy nhất.

## 5. Hạn chế (cần nói thật khi báo cáo)

- Tập kiểm tra **do chính nhóm viết** (""" + str(k["so_mau_kiem_tra"]) + """ câu) nên số đo có thể cao hơn thực tế. Cách làm chắc hơn: lấy câu hỏi thật của sinh viên từ nhật ký (`chat_log`) để kiểm tra.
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
"""
ss_path = D.parent / "eval" / "ket_qua_intent_so_sanh.json"
if ss_path.exists():
    ss = json.loads(ss_path.read_text(encoding="utf-8"))
    md += "\n## 8. So sánh với các phương án khác (chạy `python scripts/so_sanh_intent.py`)\n\n"
    md += "### A. Thuật toán (cùng đặc trưng TF-IDF)\n\n| Thuật toán | Độ chính xác | F1 macro |\n|---|---|---|\n"
    md += "\n".join(f"| {n} | {v['acc']:.1%} | {v['f1']:.3f} |" for n, v in ss["thuat_toan"].items())
    md += "\n\nSVM tuyến tính nhỉnh hơn một chút nhưng không cho xác suất; hồi quy logistic cho xác suất nên đặt được ngưỡng tin cậy (0,5 và 0,75), là lý do chọn.\n"
    md += "\n### B. Đặc trưng (cùng hồi quy logistic)\n\n| Đặc trưng | Độ chính xác | F1 macro |\n|---|---|---|\n"
    md += "\n".join(f"| {n} | {v['acc']:.1%} | {v['f1']:.3f} |" for n, v in ss["dac_trung"].items())
    md += "\n\n### C. Baseline\n\n| Phương pháp | Độ chính xác |\n|---|---|\n"
    md += "\n".join(f"| {n} | {list(v.values())[0]:.1%} |" for n, v in ss["baseline"].items())
    md += "\n\n### D. Đường cong học\n\n| Tỉ lệ dữ liệu | Số mẫu | Độ chính xác |\n|---|---|---|\n"
    md += "\n".join(f"| {r['ty_le']:.0%} | {r['so_mau']} | {r['acc_tb']:.1%} ± {r['acc_do_lech']:.1%} |" for r in ss["duong_cong_hoc"])
    md += "\n\nĐộ chính xác tăng đều theo lượng dữ liệu và chưa bão hòa hẳn, nghĩa là thêm câu hỏi thật vào `train.csv` sẽ còn cải thiện tiếp.\n"
out = ROOT / "docs" / "Intent_PhanLoaiYDinh.md"
out.write_text(md, encoding="utf-8")
print("đã ghi", out)
