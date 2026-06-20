import os
import google.generativeai as genai # pyrefly: ignore [missing-import]
from dotenv import load_dotenv # pyrefly: ignore [missing-import]

# Tải API Key
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

print("--- DANH SÁCH MODEL BẠN ĐƯỢC PHÉP DÙNG ---")
try:
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(m.name)
    print("------------------------------------------")
except Exception as e:
    print(f"Lỗi kết nối: {e}")