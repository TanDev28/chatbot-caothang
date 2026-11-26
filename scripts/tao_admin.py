"""Tạo (hoặc thêm) tài khoản quản trị.   Chạy:  python scripts/tao_admin.py ten_dang_nhap
Mật khẩu được hỏi khi chạy (không hiện trên màn hình) và chỉ lưu dạng băm trong bảng users của data/app.db."""
import getpass
import sys

import tai_khoan

if len(sys.argv) != 2:
    raise SystemExit("Cách dùng: python scripts/tao_admin.py ten_dang_nhap")
mk = getpass.getpass("Mật khẩu (tối thiểu 6 ký tự): ")
if mk != getpass.getpass("Nhập lại mật khẩu: "):
    raise SystemExit("Hai lần nhập không khớp.")
try:
    print("Đã tạo tài khoản admin, id =", tai_khoan.tao_admin(sys.argv[1], mk))
except ValueError as e:
    raise SystemExit(str(e))
