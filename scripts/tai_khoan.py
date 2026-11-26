"""Tài khoản quản trị (bảng users trong app.db) + bảng kb_document (ai tải tài liệu nào lên Sổ tay).

Sinh viên KHÔNG có tài khoản (ẩn danh bằng mã trình duyệt). Chỉ quản trị viên có tài khoản.
Mật khẩu KHÔNG bao giờ lưu dạng gốc: ta lưu "băm" (scrypt + muối ngẫu nhiên). Muốn kiểm tra thì băm mật khẩu người dùng
nhập vào rồi so sánh, nên kể cả người xem được database cũng không đọc được mật khẩu.

Tạo tài khoản admin từ dòng lệnh:   python scripts/tao_admin.py ten_dang_nhap
"""
import base64
import hashlib
import hmac
import os
import sqlite3

import chatbot

_N, _R, _P = 2 ** 14, 8, 1


def _con() -> sqlite3.Connection:
    con = chatbot._db()                      # dùng chung app.db
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'admin', is_active INTEGER NOT NULL DEFAULT 1, created TEXT, last_login TEXT);
    CREATE TABLE IF NOT EXISTS kb_document(
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT UNIQUE NOT NULL, filename TEXT,
        uploaded_by INTEGER REFERENCES users(id), uploaded_at TEXT, n_pages INTEGER, n_chunks INTEGER);
    """)
    return con


def bam_mat_khau(mat_khau: str) -> str:
    muoi = os.urandom(16)
    h = hashlib.scrypt(mat_khau.encode(), salt=muoi, n=_N, r=_R, p=_P)
    return "scrypt$" + base64.b64encode(muoi).decode() + "$" + base64.b64encode(h).decode()


def kiem_tra_mat_khau(mat_khau: str, da_bam: str) -> bool:
    try:
        _, muoi, h = da_bam.split("$")
        moi = hashlib.scrypt(mat_khau.encode(), salt=base64.b64decode(muoi), n=_N, r=_R, p=_P)
        return hmac.compare_digest(moi, base64.b64decode(h))        # so sánh không lộ thông tin qua thời gian
    except Exception:
        return False


def tao_admin(ten: str, mat_khau: str) -> int:
    ten = ten.strip()
    if not ten or len(mat_khau) < 6:
        raise ValueError("Tên đăng nhập không được rỗng và mật khẩu tối thiểu 6 ký tự.")
    con = _con()
    try:
        cur = con.execute("INSERT INTO users(username, password_hash, role, created) VALUES(?,?,?,?)",
                          (ten, bam_mat_khau(mat_khau), "admin", chatbot._now()))
        con.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError(f"Tên đăng nhập '{ten}' đã tồn tại.")
    finally:
        con.close()


def dam_bao_admin_mac_dinh(mat_khau_env: str) -> None:
    """Chưa có tài khoản nào mà .env có ADMIN_PASSWORD -> tạo tài khoản 'admin' từ mật khẩu đó (chạy lần đầu cho tiện)."""
    con = _con()
    try:
        co = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        con.close()
    if co == 0 and mat_khau_env:
        tao_admin("admin", mat_khau_env if len(mat_khau_env) >= 6 else mat_khau_env + "!!!!!!")


def dang_nhap(ten: str, mat_khau: str) -> dict | None:
    con = _con()
    try:
        u = con.execute("SELECT * FROM users WHERE username=? AND is_active=1", ((ten or "").strip(),)).fetchone()
        # luôn băm một lần dù không có user để thời gian phản hồi không lộ "tên này có tồn tại không"
        da_bam = u["password_hash"] if u else bam_mat_khau("x")
        ok = kiem_tra_mat_khau(mat_khau, da_bam)
        if not (u and ok):
            return None
        con.execute("UPDATE users SET last_login=? WHERE id=?", (chatbot._now(), u["id"]))
        con.commit()
        return {"id": u["id"], "username": u["username"], "role": u["role"]}
    finally:
        con.close()


def co_tai_khoan() -> bool:
    con = _con()
    try:
        return con.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0
    finally:
        con.close()


# ---------------------------------------------------------------- kb_document
def ghi_tai_lieu(tieu_de: str, ten_file: str, user_id: int, so_trang: int, so_chunk: int) -> None:
    con = _con()
    try:
        con.execute("""INSERT INTO kb_document(title, filename, uploaded_by, uploaded_at, n_pages, n_chunks) VALUES(?,?,?,?,?,?)
                       ON CONFLICT(title) DO UPDATE SET filename=excluded.filename, uploaded_by=excluded.uploaded_by,
                       uploaded_at=excluded.uploaded_at, n_pages=excluded.n_pages, n_chunks=excluded.n_chunks""",
                    (tieu_de, ten_file, user_id, chatbot._now(), so_trang, so_chunk))
        con.commit()
    finally:
        con.close()


def xoa_tai_lieu(tieu_de: str) -> None:
    con = _con()
    try:
        con.execute("DELETE FROM kb_document WHERE title=?", (tieu_de,))
        con.commit()
    finally:
        con.close()


def thong_tin_tai_lieu() -> dict[str, dict]:
    con = _con()
    try:
        return {r["title"]: {"nguoi_tai": r["username"], "ngay_tai": r["uploaded_at"]} for r in con.execute(
            "SELECT d.title, d.uploaded_at, u.username FROM kb_document d LEFT JOIN users u ON u.id=d.uploaded_by")}
    finally:
        con.close()
