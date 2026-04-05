import sys
import os

try:
    import google.generativeai as genai
    print(f"✅ 成功載入 google-generativeai")
    print(f"📍 模組實體路徑: {genai.__file__}")
    
    if hasattr(genai, 'GenerativeModel'):
        print(f"🌟 成功偵測到 GenerativeModel 屬性！")
    else:
        print(f"❌ 異常：在此路徑的模組中找不到 GenerativeModel")
        print(f"📁 模組目錄內容: {dir(genai)}")
        
except ImportError:
    print("❌ 錯誤：完全找不到 google-generativeai 模組，請確認虛擬環境已啟動。")

print("-" * 30)
print(f"🐍 當前 Python 執行路徑: {sys.executable}")
print(f"📊 Python 版本: {sys.version}")