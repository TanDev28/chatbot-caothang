"""BƯỚC 9: Máy chủ web (FastAPI): API chat có streaming + lịch sử ẩn danh + khu vực Admin có đăng nhập.

Chạy:  uvicorn server:app --port 8000        rồi mở http://localhost:8000
Giao diện nằm ở thư mục static/ (index.html = sinh viên, admin.html = quản trị).
"""
import json
import os
import re
import secrets
import sys
import threading
import time
from collections import OrderedDict, defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, Security, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
load_dotenv(ROOT / ".env")

if not os.getenv("GEMINI_API_KEY"):
    raise SystemExit("Chưa có GEMINI_API_KEY trong file .env (xem .env.example).")

import admin_upload          # noqa: E402
import buoc6_hoi_dap as rag  # noqa: E402
import chatbot               # noqa: E402
import intent                # noqa: E402
import lich_tools            # noqa: E402
import tai_khoan             # noqa: E402

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
MAX_PDF_MB = 20
RE_CLIENT_ID = re.compile(r"^[0-9a-fA-F-]{16,64}$")

_bearer = HTTPBearer(auto_error=False, description="Token nhận được từ POST /api/admin/login")


def lay_xac_thuc(c: HTTPAuthorizationCredentials | None = Security(_bearer)) -> str | None:
    return f"Bearer {c.credentials}" if c else None


def ma_client(x_client_id: str | None = Header(None, description="Mã ẩn danh của trình duyệt (UUID), bắt buộc",
                                               examples=["123e4567-e89b-12d3-a456-426614174000"])) -> str | None:
    return x_client_id


@asynccontextmanager
async def lifespan(app: FastAPI):
    # "Làm nóng" model embedding ở nền để câu hỏi đầu tiên không phải chờ nạp model
    tai_khoan.dam_bao_admin_mac_dinh(ADMIN_PASSWORD)
    threading.Thread(target=lambda: (rag._khoi_tao(), rag.tim_doan("khởi động")), daemon=True).start()
    yield


MO_TA_API = """
API back-end của **Chatbot hỗ trợ sinh viên Trường CĐ Kỹ thuật Cao Thắng** (RAG trên Sổ tay và chương trình đào tạo, kết hợp truy vấn SQL lịch học, lịch thi, phòng học).

**Cách thử API sinh viên:** nhập `X-Client-ID` là một mã bất kỳ gồm 16 đến 64 ký tự thuộc `0-9`, `a-f`, `-` (ví dụ `123e4567-e89b-12d3-a456-426614174000`).

**Cách thử API quản trị:** gọi `POST /api/admin/login`, sao chép `token`, bấm nút **Authorize** rồi dán token (không cần gõ chữ Bearer).
"""
NHOM_API = [
    {"name": "Thông tin", "description": "Thông tin dữ liệu lịch dùng cho giao diện"},
    {"name": "Hỏi đáp", "description": "Gửi câu hỏi (trả lời dạng streaming) và đánh giá câu trả lời"},
    {"name": "Hội thoại", "description": "Lịch sử trò chuyện ẩn danh theo X-Client-ID"},
    {"name": "Quản trị - Xác thực", "description": "Đăng nhập quản trị"},
    {"name": "Quản trị - Thống kê và đánh giá", "description": "Số liệu sử dụng, câu bị đánh giá chưa tốt, kết quả bộ kiểm thử"},
    {"name": "Quản trị - Cơ sở tri thức", "description": "Tài liệu dùng cho RAG: PDF, trang web, văn bản"},
    {"name": "Quản trị - Dữ liệu lịch", "description": "Cấu hình năm học, thay tệp lịch, nạp lại cơ sở dữ liệu"},
    {"name": "Quản trị - Bộ phân loại ý định", "description": "Huấn luyện và thử mô hình học máy"},
]

app = FastAPI(title="API Chatbot hỗ trợ sinh viên Cao Thắng", version="1.0.0", description=MO_TA_API,
              openapi_tags=NHOM_API, lifespan=lifespan)
class _KhongDemTinh(StaticFiles):
    """Luôn kiểm tra lại với máy chủ, để sửa giao diện xong là thấy ngay (không bị trình duyệt giữ bản cũ)."""
    async def get_response(self, path, scope):
        r = await super().get_response(path, scope)
        r.headers["Cache-Control"] = "no-cache"
        return r


app.mount("/static", _KhongDemTinh(directory=ROOT / "static"), name="static")


# ============================================================ TIỆN ÍCH: client id, giới hạn tốc độ, cache phiên
def client_id_hop_le(x_client_id: str | None) -> str:
    if not x_client_id or not RE_CLIENT_ID.match(x_client_id):
        raise HTTPException(400, "Thiếu hoặc sai X-Client-ID")
    return x_client_id


_lan_goi: dict[str, deque] = defaultdict(deque)
GIOI_HAN_MOI_PHUT = 12


def kiem_tra_toc_do(khoa: str, toi_da: int = GIOI_HAN_MOI_PHUT, cua_so: int = 60):
    """Mỗi client tối đa `toi_da` lần / `cua_so` giây (bảo vệ hạn mức Gemini và chống spam)."""
    now, q = time.time(), _lan_goi[khoa]
    while q and now - q[0] > cua_so:
        q.popleft()
    if len(q) >= toi_da:
        raise HTTPException(429, "Bạn gửi quá nhanh, vui lòng chờ một chút rồi thử lại.")
    q.append(now)


_phien: "OrderedDict[str, chatbot.PhienChat]" = OrderedDict()
_khoa_phien = threading.Lock()


def lay_phien(conv: dict, client_id: str, lop: str, hk: int = 0) -> "chatbot.PhienChat":
    """Lấy phiên chat đang giữ trong RAM; nếu chưa có (server vừa khởi động) thì dựng lại từ SQLite."""
    with _khoa_phien:
        p = _phien.get(conv["id"])
        if p is None or (lop and p.lop != lop) or p.hk != hk:
            p = chatbot.PhienChat(conv["id"], client_id, lop or conv.get("lop") or "",
                                  chatbot.lay_tin_nhan(conv["id"]), hk)
            _phien[conv["id"]] = p
        _phien.move_to_end(conv["id"])
        while len(_phien) > 200:
            _phien.popitem(last=False)
        return p


# ============================================================ TRANG
@app.get("/", include_in_schema=False)
def trang_chu():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/admin", include_in_schema=False)
def trang_admin():
    return FileResponse(ROOT / "static" / "admin.html")


# ============================================================ API SINH VIÊN
@app.get("/api/lop", tags=["Thông tin"], summary="Danh sách lớp",
         description="Danh sách tên lớp có trong dữ liệu lịch.")
def api_lop():
    return lich_tools.danh_sach_lop()


@app.get("/api/info", tags=["Thông tin"], summary="Thông tin dữ liệu lịch",
         description="Năm học, học kỳ hiện tại, thời điểm nạp dữ liệu gần nhất.")
def api_info():
    """Thông tin để giao diện hiển thị: năm học của dữ liệu, học kỳ hiện tại, lần nạp gần nhất."""
    m = lich_tools.lay_meta()
    return {"nam_hoc": m["nam_hoc"], "hoc_ky_hien_tai": lich_tools.hoc_ky_hien_tai(), "nap_luc": m["nap_luc"]}


@app.get("/api/conversations", tags=["Hội thoại"], summary="Danh sách cuộc trò chuyện",
         description="Các cuộc trò chuyện của mã ẩn danh đang gọi.", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}})
def api_ds_hoi_thoai(x_client_id: str | None = Depends(ma_client)):
    return chatbot.liet_ke_hoi_thoai(client_id_hop_le(x_client_id))


@app.get("/api/conversations/{conv_id}", tags=["Hội thoại"], summary="Chi tiết một cuộc trò chuyện",
         description="Thông tin và toàn bộ tin nhắn (kèm nguồn, đánh giá).", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}, 404: {"description": "Không tìm thấy"}})
def api_chi_tiet(conv_id: str, x_client_id: str | None = Depends(ma_client)):
    cid = client_id_hop_le(x_client_id)
    conv = chatbot.lay_hoi_thoai(conv_id, cid)
    if not conv:
        raise HTTPException(404, "Không tìm thấy cuộc trò chuyện")
    return {"conversation": conv, "messages": chatbot.lay_tin_nhan(conv_id)}


@app.delete("/api/conversations/{conv_id}", tags=["Hội thoại"], summary="Xóa cuộc trò chuyện",
         description="Chỉ xóa được cuộc trò chuyện của chính mình.", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}, 404: {"description": "Không tìm thấy"}})
def api_xoa(conv_id: str, x_client_id: str | None = Depends(ma_client)):
    if not chatbot.xoa_hoi_thoai(conv_id, client_id_hop_le(x_client_id)):
        raise HTTPException(404, "Không tìm thấy cuộc trò chuyện")
    _phien.pop(conv_id, None)
    return {"ok": True}


class ChatReq(BaseModel):
    conversation_id: str | None = None
    message: str = Field(..., description="Câu hỏi, tối đa 500 ký tự", examples=["Lịch học hôm nay của CĐ CNTT 24AI"])
    lop: str = Field("", description="Lớp đã chọn (có thể bỏ trống)", examples=["CĐ CNTT 24AI"])
    hk: int = Field(0, description="0 = tự động theo ngày; 1 hoặc 2 = chọn học kỳ")


def _sse(obj: dict) -> str:
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"


@app.post("/api/chat", tags=["Hỏi đáp"], summary="Gửi câu hỏi (streaming SSE)",
         description="Trả về `text/event-stream`. Mỗi dòng `data:` là một JSON: `meta` (mã hội thoại), nhiều `text` (từng đoạn câu trả lời), cuối cùng `done` (nguồn trích dẫn, `log_id`, `ttft`). Giới hạn 500 ký tự mỗi câu và 12 câu mỗi phút.", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}, 429: {"description": "Gửi quá nhanh (giới hạn tần suất)"}})
def api_chat(req: ChatReq, x_client_id: str | None = Depends(ma_client)):
    cid = client_id_hop_le(x_client_id)
    kiem_tra_toc_do("chat:" + cid)
    conv = chatbot.lay_hoi_thoai(req.conversation_id, cid) if req.conversation_id else None
    if conv is None:
        conv = chatbot.lay_hoi_thoai(chatbot.tao_hoi_thoai(cid, req.lop), cid)
    phien = lay_phien(conv, cid, req.lop.strip(), req.hk if req.hk in (1, 2) else 0)

    def luong():
        yield _sse({"type": "meta", "conversation_id": conv["id"]})
        try:
            for doan in phien.hoi(req.message):
                yield _sse({"type": "text", "t": doan})
        except Exception as e:                           # không để lộ chi tiết lỗi nội bộ cho người dùng
            print("LỖI /api/chat:", repr(e))
            yield _sse({"type": "text", "t": "\n\nXin lỗi, đã có lỗi hệ thống. Bạn vui lòng thử lại."})
        nguon = [{"doc_title": d["doc_title"], "heading": d["heading"], "url": d["url"]} for d in phien.nguon]
        yield _sse({"type": "done", "nguon": nguon, "log_id": phien.last_log_id, "ttft": phien.last_ttft})

    return StreamingResponse(luong(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


class FeedbackReq(BaseModel):
    log_id: int = Field(..., description="Mã câu trả lời, nhận ở sự kiện done của /api/chat", examples=[1])
    rating: int = Field(..., description="1 hoặc -1", examples=[1])


@app.post("/api/feedback", tags=["Hỏi đáp"], summary="Đánh giá câu trả lời",
         description="`rating` là 1 (hữu ích) hoặc -1 (chưa đúng). Mỗi câu trả lời một đánh giá; `ok=false` nghĩa là đã đánh giá rồi.", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}, 429: {"description": "Gửi quá nhanh (giới hạn tần suất)"}})
def api_feedback(req: FeedbackReq, x_client_id: str | None = Depends(ma_client)):
    cid = client_id_hop_le(x_client_id)
    if req.rating not in (1, -1):
        raise HTTPException(400, "rating phải là 1 hoặc -1")
    kiem_tra_toc_do("fb:" + cid, 30)
    return {"ok": chatbot.ghi_feedback(req.log_id, cid, req.rating)}     # ok=False: đã đánh giá rồi


# ============================================================ API ADMIN (có đăng nhập)
_token: dict[str, dict] = {}                # mã phiên -> {"het_han": ..., "id": ..., "username": ...}


class LoginReq(BaseModel):
    username: str = Field("admin", examples=["admin"])
    password: str = Field(..., examples=["mat-khau-cua-ban"])


@app.post("/api/admin/login", tags=["Quản trị - Xác thực"], summary="Đăng nhập quản trị",
         description="Trả về token dùng cho các API quản trị, hiệu lực 8 giờ. Giới hạn 5 lần mỗi 5 phút.", responses={401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}, 429: {"description": "Gửi quá nhanh (giới hạn tần suất)"}, 503: {"description": "Chưa có tài khoản quản trị"}})
def admin_login(req: LoginReq, request: Request):
    ip = request.client.host if request.client else "?"
    kiem_tra_toc_do("login:" + ip, 5, 300)                 # tối đa 5 lần thử / 5 phút / IP
    if not tai_khoan.co_tai_khoan():
        raise HTTPException(503, "Chưa có tài khoản admin. Tạo bằng: python scripts/tao_admin.py ten_dang_nhap "
                                 "(hoặc đặt ADMIN_PASSWORD trong .env rồi khởi động lại).")
    u = tai_khoan.dang_nhap(req.username, req.password)
    if not u:
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu")
    tok = secrets.token_urlsafe(32)
    _token[tok] = {"het_han": time.time() + 8 * 3600, "id": u["id"], "username": u["username"]}
    return {"token": tok, "username": u["username"]}


def can_admin(authorization: str | None) -> dict:
    tok = (authorization or "").removeprefix("Bearer ").strip()
    p = _token.get(tok)
    if not p or p["het_han"] < time.time():
        raise HTTPException(401, "Chưa đăng nhập hoặc phiên đã hết hạn")
    return p


@app.get("/api/admin/stats", tags=["Quản trị - Thống kê và đánh giá"], summary="Thống kê sử dụng",
         description="Số câu hỏi, TTFT, tỉ lệ hài lòng, câu hay gặp, danh sách Review.", responses={401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}})
def admin_stats(authorization: str | None = Depends(lay_xac_thuc)):
    can_admin(authorization)
    return chatbot.thong_ke()


@app.get("/api/admin/docs", tags=["Quản trị - Cơ sở tri thức"], summary="Danh sách tài liệu",
         description="Tài liệu trong cơ sở tri thức, số đoạn, người tải lên.", responses={401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}})
def admin_docs(authorization: str | None = Depends(lay_xac_thuc)):
    can_admin(authorization)
    rag._khoi_tao()
    metas = rag._col.get(include=["metadatas"])["metadatas"]
    dem: dict[str, dict] = {}
    for m in metas:
        d = dem.setdefault(m["doc_title"], {"tieu_de": m["doc_title"], "so_chunk": 0, "nguon": m["url"]})
        d["so_chunk"] += 1
    tt = tai_khoan.thong_tin_tai_lieu()
    for d in dem.values():
        d.update(tt.get(d["tieu_de"], {"nguoi_tai": None, "ngay_tai": None}))
    return sorted(dem.values(), key=lambda d: d["tieu_de"])


@app.delete("/api/admin/docs", tags=["Quản trị - Cơ sở tri thức"], summary="Xóa tài liệu",
         description="Xóa toàn bộ đoạn của tài liệu theo tiêu đề.", responses={401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}})
def admin_xoa_doc(tieu_de: str, authorization: str | None = Depends(lay_xac_thuc)):
    can_admin(authorization)
    rag._khoi_tao()
    rag._col.delete(where={"doc_title": tieu_de})
    tai_khoan.xoa_tai_lieu(tieu_de)
    return {"ok": True}


@app.post("/api/admin/upload", tags=["Quản trị - Cơ sở tri thức"], summary="Tải lên PDF",
         description="PDF tối đa 20 MB. PDF dạng ảnh quét cần bật `ocr` (tối đa 30 trang).", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}, 401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}, 413: {"description": "Dữ liệu vượt quá giới hạn"}, 422: {"description": "Không xử lý được dữ liệu"}})
async def admin_upload_pdf(file: UploadFile = File(...), tieu_de: str = Form(...), ocr: bool = Form(False),
                           authorization: str | None = Depends(lay_xac_thuc)):
    nguoi = can_admin(authorization)
    du_lieu = await file.read()
    if len(du_lieu) > MAX_PDF_MB * 1024 * 1024:
        raise HTTPException(413, f"File vượt quá {MAX_PDF_MB} MB")
    if not du_lieu.startswith(b"%PDF"):
        raise HTTPException(400, "Chỉ nhận file PDF hợp lệ")
    tieu_de = tieu_de.strip()
    if not tieu_de:
        raise HTTPException(400, "Thiếu tiêu đề tài liệu")
    try:
        from starlette.concurrency import run_in_threadpool      # xử lý nặng -> chạy ở luồng riêng, không chặn server
        kq = await run_in_threadpool(admin_upload.them_pdf, du_lieu, file.filename or "upload.pdf", tieu_de, ocr)
        tai_khoan.ghi_tai_lieu(tieu_de, file.filename or "upload.pdf", nguoi["id"], kq.get("so_trang"), kq.get("so_chunk"))
        return kq
    except admin_upload.PdfAnhError as e:                         # luồng ngoại lệ: PDF dạng ảnh
        raise HTTPException(422, str(e))
    except ValueError as e:                                       # vd: PDF quá nhiều trang để OCR
        raise HTTPException(400, str(e))


# ------------------------------------------------------------ Admin: dữ liệu LỊCH (thời khóa biểu, lịch thi, lịch đào tạo...)
import buoc7_nap_lich as nap_lich            # noqa: E402

_khoa_nap = threading.Lock()
TEN_FILE_HOP_LE = re.compile(r"^[\w .,()\-]+\.(xls|xlsx|pdf)$", re.IGNORECASE | re.UNICODE)


@app.get("/api/admin/lich", tags=["Quản trị - Dữ liệu lịch"], summary="Cấu hình và tệp lịch",
         description="Cấu hình năm học, thông tin lần nạp, trạng thái các tệp lịch.", responses={401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}})
def admin_lich(authorization: str | None = Depends(lay_xac_thuc)):
    can_admin(authorization)
    files = []
    for vai_tro, ten in nap_lich.cac_file_can():
        f = nap_lich.SRC / ten
        files.append({"vai_tro": vai_tro, "ten": ten, "co": f.exists(),
                      "kich_co_kb": round(f.stat().st_size / 1024) if f.exists() else 0,
                      "sua_luc": time.strftime("%Y-%m-%d %H:%M", time.localtime(f.stat().st_mtime)) if f.exists() else None})
    return {"cau_hinh": nap_lich.doc_cau_hinh(), "meta": lich_tools.lay_meta(), "files": files}


class CauHinhReq(BaseModel):
    nam_hoc: str = Field(..., examples=["2026-2027"])
    tuan_1: str = Field(..., description="Thứ Hai đầu tiên của tuần 1", examples=["2026-08-24"])
    het_hk1: str = Field(..., description="Ngày cuối học kỳ 1", examples=["2027-01-17"])


@app.put("/api/admin/lich/cau-hinh", tags=["Quản trị - Dữ liệu lịch"], summary="Lưu cấu hình năm học",
         description="`tuan_1` phải là thứ Hai; `het_hk1` sau `tuan_1`.", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}, 401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}})
def admin_cau_hinh(req: CauHinhReq, authorization: str | None = Depends(lay_xac_thuc)):
    can_admin(authorization)
    from datetime import date
    try:
        t1, h1 = date.fromisoformat(req.tuan_1), date.fromisoformat(req.het_hk1)
    except ValueError:
        raise HTTPException(400, "Ngày phải có dạng YYYY-MM-DD")
    if t1.weekday() != 0:
        raise HTTPException(400, "Ngày bắt đầu tuần 1 phải là thứ Hai")
    if h1 <= t1:
        raise HTTPException(400, "Ngày kết thúc HK1 phải sau tuần 1")
    if not re.fullmatch(r"\d{4}-\d{4}", req.nam_hoc.strip()):
        raise HTTPException(400, "Năm học có dạng 2026-2027")
    nap_lich.FILE_CAU_HINH.parent.mkdir(parents=True, exist_ok=True)
    nap_lich.FILE_CAU_HINH.write_text(json.dumps({"nam_hoc": req.nam_hoc.strip(), "tuan_1": req.tuan_1, "het_hk1": req.het_hk1},
                                                  ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True, "ghi_chu": "Đã lưu. Bấm 'Nạp lại dữ liệu lịch' để áp dụng."}


@app.post("/api/admin/lich/upload", tags=["Quản trị - Dữ liệu lịch"], summary="Thay tệp lịch",
         description="Tệp xls, xlsx hoặc pdf, tối đa 30 MB.", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}, 401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}, 413: {"description": "Dữ liệu vượt quá giới hạn"}})
async def admin_lich_upload(file: UploadFile = File(...), authorization: str | None = Depends(lay_xac_thuc)):
    """Thay (hoặc thêm) 1 file lịch trong src/. Tên file phải trùng tên file hệ thống đang chờ thì mới được dùng."""
    can_admin(authorization)
    ten = Path(file.filename or "").name
    if not TEN_FILE_HOP_LE.match(ten):
        raise HTTPException(400, "Chỉ nhận file .xls, .xlsx hoặc .pdf với tên không chứa ký tự lạ")
    du_lieu = await file.read()
    if len(du_lieu) > 30 * 1024 * 1024:
        raise HTTPException(413, "File vượt quá 30 MB")
    dau_hop_le = (du_lieu.startswith(b"%PDF") if ten.lower().endswith(".pdf")
                  else du_lieu[:4] in (b"PK\x03\x04", b"\xd0\xcf\x11\xe0"))
    if not dau_hop_le:
        raise HTTPException(400, "Nội dung file không đúng định dạng Excel/PDF")
    cho_doi = {t for _, t in nap_lich.cac_file_can()}
    (nap_lich.SRC).mkdir(parents=True, exist_ok=True)
    (nap_lich.SRC / ten).write_bytes(du_lieu)
    return {"ok": True, "ten": ten, "duoc_dung": ten in cho_doi,
            "ghi_chu": None if ten in cho_doi else "Tên file không trùng với danh sách file hệ thống cần, file được lưu nhưng CHƯA được dùng."}


@app.post("/api/admin/lich/nap", tags=["Quản trị - Dữ liệu lịch"], summary="Nạp lại dữ liệu lịch",
         description="Nạp vào cơ sở dữ liệu tạm, chỉ thay bản cũ khi thành công.", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}, 401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}, 409: {"description": "Đang có tiến trình khác chạy"}, 422: {"description": "Không xử lý được dữ liệu"}})
async def admin_nap_lich(authorization: str | None = Depends(lay_xac_thuc)):
    can_admin(authorization)
    if not _khoa_nap.acquire(blocking=False):
        raise HTTPException(409, "Đang nạp dữ liệu, vui lòng chờ")
    try:
        from starlette.concurrency import run_in_threadpool
        try:
            kq = await run_in_threadpool(nap_lich.main)
        except (FileNotFoundError, ValueError) as e:
            raise HTTPException(400, str(e))
        except Exception as e:                      # file sai định dạng/cấu trúc -> báo rõ, dữ liệu cũ vẫn giữ nguyên
            print("LỖI nạp lịch:", repr(e))
            raise HTTPException(422, f"Không đọc được dữ liệu ({type(e).__name__}). Dữ liệu cũ vẫn được giữ nguyên.")
        with _khoa_phien:
            _phien.clear()                          # các phiên đang giữ prompt cũ (năm học, học kỳ) -> dựng lại
        return {"ok": True, **kq}
    finally:
        _khoa_nap.release()


# ------------------------------------------------------------ Admin: bộ phân loại ý định (AI)
class IntentReq(BaseModel):
    text: str


@app.get("/api/admin/intent", tags=["Quản trị - Bộ phân loại ý định"], summary="Kết quả bộ phân loại",
         description="Độ chính xác, F1, các câu đoán sai của lần huấn luyện gần nhất.", responses={401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}})
def admin_intent(authorization: str | None = Depends(lay_xac_thuc)):
    can_admin(authorization)
    return {"ket_qua": intent.doc_ket_qua(), "nhan_vn": intent.NHAN_VN}


@app.post("/api/admin/intent/train", tags=["Quản trị - Bộ phân loại ý định"], summary="Huấn luyện lại",
         description="Huấn luyện và áp dụng ngay mô hình mới.", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}, 401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}, 409: {"description": "Đang có tiến trình khác chạy"}, 422: {"description": "Không xử lý được dữ liệu"}})
async def admin_intent_train(authorization: str | None = Depends(lay_xac_thuc)):
    can_admin(authorization)
    if not _khoa_huan_luyen.acquire(blocking=False):
        raise HTTPException(409, "Đang huấn luyện, vui lòng chờ")
    try:
        from starlette.concurrency import run_in_threadpool
        try:
            return {"ok": True, "ket_qua": await run_in_threadpool(intent.huan_luyen)}
        except FileNotFoundError:
            raise HTTPException(400, "Thiếu data/intent/train.csv hoặc test.csv (chạy python scripts/intent_data.py).")
        except Exception as e:
            print("LỖI huấn luyện ý định:", repr(e))
            raise HTTPException(422, f"Huấn luyện thất bại ({type(e).__name__}). Mô hình cũ vẫn được giữ nguyên.")
    finally:
        _khoa_huan_luyen.release()


@app.post("/api/admin/intent/predict", tags=["Quản trị - Bộ phân loại ý định"], summary="Thử dự đoán ý định",
         description="Ý định, xác suất và ba khả năng cao nhất của một câu.", responses={401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}, 404: {"description": "Không tìm thấy"}})
def admin_intent_predict(req: IntentReq, authorization: str | None = Depends(lay_xac_thuc)):
    can_admin(authorization)
    r = intent.du_doan(req.text[:500])
    if r is None:
        raise HTTPException(404, "Chưa có mô hình ý định (hãy huấn luyện trước).")
    return {"nhan": r[0], "ten": intent.NHAN_VN.get(r[0], r[0]), "xac_suat": r[1], "top": r[2]}


_khoa_huan_luyen = threading.Lock()


# ------------------------------------------------------------ Admin: thêm tri thức từ văn bản dán vào hoặc từ đường dẫn web
class KbTextReq(BaseModel):
    tieu_de: str
    noi_dung: str
    url: str = ""


class KbUrlReq(BaseModel):
    tieu_de: str
    url: str


async def _them_tri_thuc(ham, nguoi, tieu_de, nguon, *args):
    from starlette.concurrency import run_in_threadpool
    if not tieu_de.strip():
        raise HTTPException(400, "Thiếu tiêu đề tài liệu")
    try:
        kq = await run_in_threadpool(ham, tieu_de.strip(), *args)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:                                   # lỗi mạng, trang chặn truy cập...
        print("LỖI thêm tri thức:", repr(e))
        raise HTTPException(422, f"Không xử lý được nguồn này ({type(e).__name__}).")
    tai_khoan.ghi_tai_lieu(tieu_de.strip(), nguon, nguoi["id"], 0, kq["so_chunk"])
    return kq


@app.post("/api/admin/kb/text", tags=["Quản trị - Cơ sở tri thức"], summary="Thêm tri thức từ văn bản",
         description="Dán nội dung văn bản (tối đa 200.000 ký tự).", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}, 401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}, 413: {"description": "Dữ liệu vượt quá giới hạn"}, 422: {"description": "Không xử lý được dữ liệu"}})
async def admin_kb_text(req: KbTextReq, authorization: str | None = Depends(lay_xac_thuc)):
    nguoi = can_admin(authorization)
    if len(req.noi_dung) > 200_000:
        raise HTTPException(413, "Nội dung quá dài (tối đa 200.000 ký tự)")
    return await _them_tri_thuc(admin_upload.them_van_ban, nguoi, req.tieu_de, req.url or "văn bản nhập tay", req.noi_dung, req.url)


@app.post("/api/admin/kb/url", tags=["Quản trị - Cơ sở tri thức"], summary="Thêm tri thức từ trang web",
         description="Địa chỉ http/https công cộng, trang tối đa 3 MB.", responses={400: {"description": "Dữ liệu gửi lên không hợp lệ"}, 401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}, 422: {"description": "Không xử lý được dữ liệu"}})
async def admin_kb_url(req: KbUrlReq, authorization: str | None = Depends(lay_xac_thuc)):
    nguoi = can_admin(authorization)
    return await _them_tri_thuc(admin_upload.them_url, nguoi, req.tieu_de, req.url, req.url)


# ------------------------------------------------------------ Admin: kết quả đánh giá hệ thống (từ data/eval)
@app.get("/api/admin/danh-gia", tags=["Quản trị - Thống kê và đánh giá"], summary="Kết quả bộ kiểm thử",
         description="Tổng hợp kết quả đánh giá đầu-cuối đã chạy.", responses={401: {"description": "Chưa đăng nhập, token sai hoặc hết hạn"}})
def admin_danh_gia(authorization: str | None = Depends(lay_xac_thuc)):
    can_admin(authorization)
    import statistics
    tep = ROOT / "data" / "eval" / "ket_qua_e2e.json"
    if not tep.exists():
        return {"co_du_lieu": False}
    kq = json.loads(tep.read_text(encoding="utf-8"))
    nhom: dict = {}
    for r in kq:
        g = nhom.setdefault(r["nhom"], {"n": 0, "dat": 0, "loi": 0})
        g["n"] += 1
        g["dat"] += 1 if r["dat"] else 0
        g["loi"] += 1 if r["loi_he_thong"] else 0
    tt = sorted(r["ttft"] for r in kq if not r["loi_he_thong"] and len(r["cau"]) == 1)
    return {"co_du_lieu": True, "tong": len(kq), "dat": sum(1 for r in kq if r["dat"]), "theo_nhom": nhom,
            "ttft": {"tb": statistics.mean(tt), "p50": statistics.median(tt), "p95": tt[min(len(tt) - 1, int(len(tt) * 0.95))],
                     "le3": sum(1 for x in tt if x <= 3) / len(tt)} if tt else None,
            "chua_dat": [{"id": r["id"], "nhom": r["nhom"], "cau": r["cau"][-1], "tra_loi": r["tra_loi"][:300]} for r in kq if not r["dat"]][:40],
            "cap_nhat": time.strftime("%Y-%m-%d %H:%M", time.localtime(tep.stat().st_mtime))}
