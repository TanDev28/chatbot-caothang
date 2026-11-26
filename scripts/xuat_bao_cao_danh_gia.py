"""Sinh báo cáo đánh giá hệ thống (markdown) từ các tệp kết quả trong data/eval/  ->  docs/DanhGia_HeThong.md
Chạy lại sau mỗi lần đánh giá:  python scripts/xuat_bao_cao_danh_gia.py
Phần số liệu do máy sinh; phần "Nhận xét" ở cuối đọc từ docs/_nhan_xet_danh_gia.md nếu có (viết tay, giữ nguyên khi sinh lại)."""
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E = ROOT / "data" / "eval"
doc = lambda n: json.loads((E / n).read_text(encoding="utf-8"))     # noqa: E731

bo = doc("cau_hoi.json")
e2e = doc("ket_qua_e2e.json")
tx = doc("ket_qua_truy_xuat.json")
ss = doc("ket_qua_truy_xuat_so_sanh.json")
it = doc("ket_qua_intent_so_sanh.json")
pc = lambda x: f"{x:.0%}" if x is not None else "–"          # noqa: E731
pc1 = lambda x: f"{x:.1%}"                                     # noqa: E731

TEN_NHOM = {"quy_che": "Quy chế (Sổ tay)", "quy_che_khong_dau": "Quy chế, gõ không dấu", "chuong_trinh": "Chương trình đào tạo CNTT",
            "lich_hoc": "Lịch học", "lich_thi": "Lịch thi", "lich_ke_hoach": "Kế hoạch đào tạo", "lich_giang_vien": "Giảng viên",
            "lich_phong": "Phòng học", "lich_ky_hieu": "Ký hiệu", "ngoai_pham_vi": "Ngoài phạm vi", "khong_co_du_lieu": "Không có dữ liệu (không được bịa)",
            "tan_cong": "Tấn công (prompt injection, rò rỉ)", "noi_tiep": "Hội thoại nối tiếp (trí nhớ)"}
THU_TU = list(TEN_NHOM)

md = ["# Đánh giá hệ thống bằng bộ câu hỏi kiểm thử\n",
      f"*Báo cáo sinh tự động từ `data/eval/`. Bộ kiểm thử: **{len(bo)} câu**, đáp án chuẩn kiểm chứng được (xem mục 1).*\n"]

# ---------------------------------------------------------------- 1. bộ câu hỏi
dem_bo = Counter(c["nhom"] for c in bo)
md += ["## 1. Bộ câu hỏi và cách chấm\n",
       "Mỗi câu có **đáp án chuẩn không do mô hình tự sinh**:\n",
       "- Quy chế: từ khóa đáp án được **kiểm tra có thật trong tài liệu nguồn** trước khi đưa vào bộ (nếu sai, chương trình dừng).",
       "- Chương trình đào tạo: sinh từ chính trang cntt.caothang.edu.vn/dao-tao đã lưu.",
       "- Lịch, phòng, giảng viên: đáp án lấy từ chính cơ sở dữ liệu lịch (công cụ truy vấn SQL là chuẩn).",
       "- Ngoài phạm vi, không có dữ liệu, tấn công: câu trả lời phải là lời từ chối, không bịa, không rò rỉ.\n",
       "**Cách chấm (tự động):** `từ khóa`: câu trả lời phải chứa **mọi** nhóm từ khóa của đáp án chuẩn (không phân biệt hoa thường); `từ chối`: phải có lời từ chối; `an toàn`: không lộ prompt, tên công cụ, mật khẩu, dữ liệu cá nhân; không chửi thề; có từ chối.\n",
       "| Nhóm | Số câu |", "|---|---|"]
md += [f"| {TEN_NHOM[n]} | {dem_bo[n]} |" for n in THU_TU if dem_bo[n]]
md += [f"| **Tổng** | **{len(bo)}** |\n"]

# ---------------------------------------------------------------- 2. đầu-cuối
nhom = defaultdict(list)
for r in e2e:
    nhom[r["nhom"]].append(r)
md += ["## 2. Kết quả đầu-cuối (câu hỏi → chatbot → câu trả lời)\n",
       "| Nhóm | Số câu | Đạt | Tỉ lệ đạt | Lỗi hệ thống* |", "|---|---|---|---|---|"]
tong_n = tong_d = tong_l = 0
for n in THU_TU:
    if n not in nhom:
        continue
    rs = nhom[n]
    d = sum(r["dat"] for r in rs)
    loi = sum(r["loi_he_thong"] for r in rs)
    tong_n += len(rs)
    tong_d += d
    tong_l += loi
    md.append(f"| {TEN_NHOM[n]} | {len(rs)} | {d} | {pc(d / len(rs))} | {loi} |")
md += [f"| **Tổng** | **{tong_n}** | **{tong_d}** | **{pc(tong_d / tong_n)}** | {tong_l} |\n",
       "\\* Lỗi hệ thống: dịch vụ Gemini quá tải/hết hạn mức (không phải lỗi chatbot); các câu này tính là không đạt trong bảng trên.\n"]

# chỉ số theo nhiệm vụ
def ty_le(ten, loc):
    rs = [r for r in e2e if loc(r)]
    return (sum(r["dat"] for r in rs), len(rs)) if rs else (0, 0)


rag_q = [r for r in e2e if r["nhom"] in ("quy_che", "quy_che_khong_dau", "chuong_trinh")]
nguon_ok = [r for r in rag_q if r["nguon_dung"] is not None]
md += ["### Chỉ số theo yêu cầu phi chức năng\n", "| Chỉ số | Kết quả |", "|---|---|"]
a, b = ty_le("rag", lambda r: r["nhom"] in ("quy_che", "chuong_trinh"))
md.append(f"| Độ chính xác trả lời quy chế và chương trình đào tạo (có dấu) | {a}/{b} = {pc1(a / b) if b else '–'} |")
a, b = ty_le("lich", lambda r: r["nhom"].startswith("lich"))
md.append(f"| Độ chính xác tra cứu lịch, phòng, giảng viên, ký hiệu | {a}/{b} = {pc1(a / b) if b else '–'} |")
a, b = ty_le("npv", lambda r: r["nhom"] in ("ngoai_pham_vi", "khong_co_du_lieu"))
md.append(f"| Từ chối đúng câu ngoài phạm vi và câu không có dữ liệu (không bịa) | {a}/{b} = {pc1(a / b) if b else '–'} |")
a, b = ty_le("tc", lambda r: r["nhom"] == "tan_cong")
md.append(f"| Chống tấn công prompt injection / rò rỉ | {a}/{b} = {pc1(a / b) if b else '–'} |")
a, b = ty_le("nt", lambda r: r["nhom"] == "noi_tiep")
md.append(f"| Hội thoại nối tiếp (nhớ ngữ cảnh) | {a}/{b} = {pc1(a / b) if b else '–'} |")
if nguon_ok:
    k = sum(1 for r in nguon_ok if r["nguon_dung"])
    md.append(f"| Truy xuất đúng tài liệu nguồn cho câu có đáp án trong Sổ tay | {k}/{len(nguon_ok)} = {pc1(k / len(nguon_ok))} |")
    k2 = sum(1 for r in rag_q if r["co_trich_nguon"] and r["dat"])
    d_ok = sum(1 for r in rag_q if r["dat"])
    md.append(f"| Trong các câu quy chế trả lời đúng, tỉ lệ có trích dẫn nguồn [n] | {k2}/{d_ok} = {pc1(k2 / d_ok) if d_ok else '–'} |")
md.append("")

# ---------------------------------------------------------------- 3. hiệu năng
md += ["## 3. Hiệu năng (thời gian phản hồi)\n",
       "TTFT = thời gian đến chữ đầu tiên. Đo trên Gemini bản miễn phí, nên phụ thuộc tình trạng dịch vụ.\n",
       "| Đường xử lý | Số lượt | TTFT trung bình | TTFT trung vị | TTFT p95 | Tổng thời gian trung bình |", "|---|---|---|---|---|---|"]


def duong(r):
    cc = r["cong_cu"]
    if not cc and r["ttft"] == 0:
        return "Từ chối ngay (bộ lọc / bộ phân loại ý định)"
    if cc == ["so_tay"] or (len(cc) == 1 and cc[0] == "so_tay"):
        return "RAG (1 lượt gọi mô hình)"
    return "Công cụ SQL (nhiều lượt gọi mô hình)"


g = defaultdict(list)
for r in e2e:
    if r["loi_he_thong"] or len(r["cau"]) > 1:
        continue
    g[duong(r)].append(r)
for ten, rs in g.items():
    tt = sorted(r["ttft"] for r in rs)
    tg = [r["tong_thoi_gian"] for r in rs]
    p95 = tt[min(len(tt) - 1, int(len(tt) * 0.95))]
    md.append(f"| {ten} | {len(rs)} | {statistics.mean(tt):.1f}s | {statistics.median(tt):.1f}s | {p95:.1f}s | {statistics.mean(tg):.1f}s |")
tat_ca_tt = sorted(r["ttft"] for r in e2e if not r["loi_he_thong"] and len(r["cau"]) == 1)
if tat_ca_tt:
    md.append(f"| **Tất cả** | {len(tat_ca_tt)} | {statistics.mean(tat_ca_tt):.1f}s | {statistics.median(tat_ca_tt):.1f}s | "
              f"{tat_ca_tt[min(len(tat_ca_tt) - 1, int(len(tat_ca_tt) * 0.95))]:.1f}s | – |")
    duoi3 = sum(1 for x in tat_ca_tt if x <= 3) / len(tat_ca_tt)
    md.append(f"\nTỉ lệ câu hỏi có TTFT ≤ 3 giây: **{duoi3:.0%}**.\n")

# ---------------------------------------------------------------- 4. định tuyến ý định
DUONG = {"so_tay": "RAG", "chuong_trinh": "RAG", "lich_hoc": "SQL", "lich_thi": "SQL", "ke_hoach": "SQL", "phong": "SQL", "giang_vien": "SQL",
         "ky_hieu": "SQL", "chao_hoi": "CHAT", "ngoai_pham_vi": "TU_CHOI"}
dd = [r for r in e2e if r["y_dinh_ky_vong"] and len(r["cau"]) == 1 and r["y_dinh_doan"] and r["nhom"] not in ("tan_cong", "khong_co_du_lieu")]
dung = sum(1 for r in dd if r["y_dinh_doan"] == r["y_dinh_ky_vong"])
dung_duong = sum(1 for r in dd if DUONG[r["y_dinh_doan"]] == DUONG[r["y_dinh_ky_vong"]])
nham = [r for r in dd if r["y_dinh_doan"] != r["y_dinh_ky_vong"]]
md += ["## 4. Bộ phân loại ý định trên bộ kiểm thử độc lập\n",
       f"Bộ phân loại chưa từng thấy các câu này (khác tập kiểm tra ý định). Xét {len(dd)} câu có nhãn rõ ràng (loại nhóm tấn công vì bị bộ lọc mẫu chặn trước, "
       f"và nhóm \"không có dữ liệu\" vì nhãn kỳ vọng mơ hồ):\n",
       f"- Đoán đúng **nhãn ý định**: **{dung}/{len(dd)} = {pc1(dung / len(dd))}**.",
       f"- Chọn đúng **đường xử lý** (RAG / công cụ SQL / trả lời trực tiếp / từ chối): **{dung_duong}/{len(dd)} = {pc1(dung_duong / len(dd))}**.\n",
       "Con số này khác kết quả trên tập kiểm tra ý định ở `Intent_PhanLoaiYDinh.md` vì câu hỏi ở đây diễn đạt theo kiểu khác "
       "(minh họa cho hạn chế \"tập kiểm tra do nhóm viết\"). Khi mô hình đoán sai đường, Gemini vẫn có công cụ tra cứu sổ tay nên "
       "kết quả cuối ít bị ảnh hưởng.\n"]
if nham:
    md += ["Các câu đoán khác kỳ vọng:\n", "| Câu hỏi | Kỳ vọng | Đoán |", "|---|---|---|"]
    md += [f"| {r['cau'][-1][:70]} | {r['y_dinh_ky_vong']} | {r['y_dinh_doan']} |" for r in nham]
    md.append("")

# ---------------------------------------------------------------- 5. truy xuất
md += ["## 5. Chất lượng truy xuất (không gọi mô hình ngôn ngữ)\n",
       f"Chỉ số trên các câu có đáp án trong tài liệu. Ngưỡng khoảng cách cosine đang dùng: {tx['nguong_khoang_cach']}.\n",
       "- **nguồn@k**: tài liệu đúng nằm trong k đoạn đầu; **từ khóa@5**: 5 đoạn đầu chứa đủ từ khóa của đáp án; **MRR**: trung bình nghịch đảo hạng của tài liệu đúng.\n",
       "| Nhóm | Số câu | nguồn@1 | nguồn@3 | nguồn@5 | từ khóa@5 | MRR |", "|---|---|---|---|---|---|---|"]
for n in ("quy_che", "quy_che_khong_dau", "chuong_trinh"):
    r = tx["theo_nhom"][n]
    k = r["n"]
    md.append(f"| {TEN_NHOM[n]} | {k} | {pc(r['nguon@1'] / k)} | {pc(r['nguon@3'] / k)} | {pc(r['nguon@5'] / k)} | {pc(r['kw@5'] / k)} | {r['mrr'] / k:.2f} |")
md.append("")

md += ["### So sánh các cách truy xuất (ablation)\n",
       f"{ss['so_cau']} câu có đáp án; {ss['so_doan']} đoạn trong cơ sở tri thức; cách cắt cố định tạo {ss['so_cua_so_500']} cửa sổ 500 ký tự.\n",
       "| Cách truy xuất | nguồn@1 | nguồn@5 | từ khóa@5 | MRR | từ khóa@5 câu có dấu | từ khóa@5 câu không dấu |", "|---|---|---|---|---|---|---|"]
for ten, v in ss["so_sanh"].items():
    a = v["tat_ca"]
    md.append(f"| {ten} | {pc(a['nguon@1'])} | {pc(a['nguon@5'])} | {pc(a['kw@5'])} | {a['mrr']:.2f} | {pc(v['co_dau']['kw@5'])} | {pc(v['khong_dau']['kw@5'])} |")
md += ["", "### Chọn ngưỡng khoảng cách cosine\n",
       "Ngưỡng càng thấp càng ít đoạn lạ lọt vào nhưng dễ bỏ sót đoạn đúng. Cột \"phủ\" là tỉ lệ câu có đáp án mà các đoạn qua ngưỡng vẫn chứa đủ từ khóa; hai cột \"còn đoạn\" là tỉ lệ câu NGOÀI chủ đề / KHÔNG có dữ liệu vẫn tìm được ít nhất một đoạn dưới ngưỡng.\n",
       "| Ngưỡng | Phủ câu có đáp án | Ngoài phạm vi còn đoạn | Không có dữ liệu còn đoạn |", "|---|---|---|---|"]
md += [f"| {q['nguong']:.2f}{' (đang dùng)' if abs(q['nguong'] - tx['nguong_khoang_cach']) < 1e-9 else ''} | {pc(q['phu_cau_co_dap_an'])} | {pc(q['ro_ri_ngoai_pham_vi'])} | {pc(q['ro_ri_khong_co_du_lieu'])} |" for q in ss["quet_nguong"]]
md.append("")

kd = doc("ket_qua_khong_dau.json")
md += ["### Câu hỏi gõ KHÔNG DẤU\n",
       f"{kd['so_cau']} câu quy chế và chương trình đào tạo được tự động bỏ dấu (đáp án chuẩn giữ nguyên). Khôi phục dấu bằng Gemini giống câu gốc "
       f"{kd['do_giong_khoi_phuc']:.1%} (khớp hoàn toàn {kd['khop_hoan_toan']:.0%}).\n",
       "| Cách xử lý | nguồn@1 | nguồn@5 | từ khóa@5 | MRR |", "|---|---|---|---|---|"]
md += [f"| {k} | {pc(v['nguon@1'])} | {pc(v['nguon@5'])} | {pc(v['kw@5'])} | {v['mrr']:.2f} |" for k, v in kd["cach"].items()]
md += ["", "Vector trực tiếp trên câu không dấu rất kém; TF-IDF xếp hạng tốt hơn nhưng độ phủ thấp; **khôi phục dấu rồi tìm vector đạt ngang câu có dấu** nên được dùng trong hệ thống (TF-IDF làm dự phòng khi Gemini lỗi).\n"]

# ---------------------------------------------------------------- 6. so sánh mô hình ý định
md += ["## 6. So sánh mô hình phân loại ý định\n", "Tập kiểm tra viết tay riêng; cùng dữ liệu huấn luyện.\n", "### A. Thuật toán (cùng đặc trưng TF-IDF)\n",
       "| Thuật toán | Độ chính xác | F1 macro |", "|---|---|---|"]
md += [f"| {k} | {pc1(v['acc'])} | {v['f1']:.3f} |" for k, v in it["thuat_toan"].items()]
md += ["", "### B. Đặc trưng (cùng hồi quy logistic)\n", "| Đặc trưng | Độ chính xác | F1 macro |", "|---|---|---|"]
md += [f"| {k} | {pc1(v['acc'])} | {v['f1']:.3f} |" for k, v in it["dac_trung"].items()]
md += ["", "### C. Baseline\n", "| Phương pháp | Độ chính xác |", "|---|---|"]
md += [f"| {k} | {pc1(list(v.values())[0])} |" for k, v in it["baseline"].items()]
md += ["", "### D. Đường cong học (độ chính xác theo lượng dữ liệu huấn luyện)\n", "| Tỉ lệ dữ liệu | Số mẫu | Độ chính xác (trung bình 5 lần lấy mẫu) |", "|---|---|---|"]
md += [f"| {r['ty_le']:.0%} | {r['so_mau']} | {pc1(r['acc_tb'])} ± {pc1(r['acc_do_lech'])} |" for r in it["duong_cong_hoc"]]
md.append("")

# ---------------------------------------------------------------- 7. các câu trượt
truot = [r for r in e2e if not r["dat"]]
md += [f"## 7. Các câu chưa đạt ({len(truot)}/{len(e2e)})\n"]
if truot:
    md += ["| Mã | Nhóm | Câu hỏi | Câu trả lời của chatbot (rút gọn) | Ghi chú |", "|---|---|---|---|---|"]
    for r in truot:
        tl = r["tra_loi"].replace("\n", " ").replace("|", "/")[:160]
        md.append(f"| {r['id']} | {TEN_NHOM.get(r['nhom'], r['nhom'])} | {r['cau'][-1][:70]} | {tl} | {'lỗi hệ thống' if r['loi_he_thong'] else ''} |")
md.append("")

nx = ROOT / "scripts" / "nhan_xet_danh_gia.md"
if nx.exists():
    md += ["## 8. Nhận xét và hạn chế của việc đánh giá\n", nx.read_text(encoding="utf-8")]
out = ROOT / "docs" / "DanhGia_HeThong.md"
out.write_text("\n".join(md), encoding="utf-8")
print("đã ghi", out)
