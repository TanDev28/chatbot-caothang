"""BƯỚC 6a: Kiểm tra API key hoạt động và liệt kê model dùng được.

Chạy:  python scripts/buoc6_kiem_tra_gemini.py
"""
import os

from dotenv import load_dotenv
from google import genai

from config import GEMINI_MODEL, ROOT

load_dotenv(ROOT / ".env")                      # đọc file .env ở thư mục gốc
key = os.getenv("GEMINI_API_KEY")
if not key or key.startswith("dan_key"):
    raise SystemExit("Chưa có GEMINI_API_KEY trong file .env")

client = genai.Client(api_key=key)

print("Các model hỗ trợ generateContent:")
for m in client.models.list():
    if "generateContent" in (m.supported_actions or []):
        print("  ", m.name)

print(f"\nThử gọi {GEMINI_MODEL} ...")
r = client.models.generate_content(model=GEMINI_MODEL, contents="Chào bằng đúng một câu tiếng Việt.")
print(r.text)
