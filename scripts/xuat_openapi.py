"""Xuất tài liệu API (chuẩn OpenAPI, dùng cho Swagger UI) ra docs/openapi.json.

Chạy:  python scripts/xuat_openapi.py
Khi máy chủ đang chạy cũng xem được tại: http://localhost:8000/docs (Swagger UI) và /openapi.json.
Chỉ xuất mô tả API, không chứa khóa hay dữ liệu.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("GEMINI_API_KEY", "khong-dung-khi-xuat-tai-lieu")   # không gọi Gemini, chỉ cần để nạp được server

import server  # noqa: E402

DICH = ROOT / "docs" / "openapi.json"
tai_lieu = server.app.openapi()
DICH.write_text(json.dumps(tai_lieu, ensure_ascii=False, indent=2), encoding="utf-8")
so_api = sum(len(v) for v in tai_lieu["paths"].values())
print(f"Đã xuất {DICH} ({so_api} API, {len(tai_lieu['paths'])} đường dẫn)")
