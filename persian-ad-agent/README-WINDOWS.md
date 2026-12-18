# راهنمای کامل اجرای پروژه در Windows 10/11

## 1. پیش‌نیازها
- Python 3.11 یا جدیدتر
- Git
- FFmpeg (برای ساخت MP4 محلی)
- فونت فارسی TTF مانند Vazirmatn یا Tahoma

بررسی Python:
```powershell
py --version
```

برای نصب FFmpeg می‌توان از https://www.gyan.dev/ffmpeg/builds/ نسخه release essentials استفاده کرد. پس از Extract، پوشه bin را به PATH اضافه کن و PowerShell را دوباره باز کن:
```powershell
ffmpeg -version
```

## 2. دریافت کد
```powershell
git clone https://github.com/pouyanaderi/Persian-Ad-Agent.git
cd Persian-Ad-Agent\persian-ad-agent
```

اگر مخزن را قبلاً clone کرده‌ای:
```powershell
git pull
cd persian-ad-agent
```

## 3. محیط مجازی و نصب
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

در صورت خطای Execution Policy:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 4. تنظیم فونت
فونت TTF فارسی نصب کن و مسیر دقیق را در `.env` قرار بده:
```dotenv
FONT_PATH=C:/Windows/Fonts/tahoma.ttf
```
یا مسیر فونت Vazirmatn نصب‌شده را استفاده کن. برای بررسی مسیر در PowerShell:
```powershell
Test-Path C:\Windows\Fonts\tahoma.ttf
```

## 5. اجرای برنامه
```powershell
python -m uvicorn app.main:app --reload
```
مرورگر: http://127.0.0.1:8000

## 6. اتصال FreeLLMAPI
FreeLLMAPI Desktop را اجرا کن و مقدارهای زیر را در فایل .env قرار بده:
```dotenv
FREELLMAPI_BASE_URL=http://127.0.0.1:31415/v1
FREELLMAPI_API_KEY=YOUR_UNIFIED_KEY
FREELLMAPI_TEXT_MODEL=auto
```
کلید را در GitHub یا چت منتشر نکن. از رابط وب گزینه FreeLLMAPI را برای تولید متن/تحلیل تصویر انتخاب کن. برنامه مدل‌های در دسترس را به‌شکل محدود آزمایش می‌کند و نتیجه را در لاگ ترمینال نشان می‌دهد.

## 7. ساخت اولین ویدیو
- عکس JPG/PNG/WEBP حداکثر 15MB انتخاب کن.
- توضیح محصول را به فارسی بنویس.
- برای شروع هر دو provider را روی حالت محلی بگذار.
- مدت 4 تا 20 ثانیه و نسبت 9:16 یا 16:9 را انتخاب کن.
- MP4 و SRT پس از پایان در صفحه قابل دریافت‌اند.

## 8. اجرای تست
```powershell
pytest -q
```

## عیب‌یابی
- `ffmpeg is not recognized`: مسیر bin را به PATH اضافه کن یا `FFMPEG_BIN` را در .env با مسیر کامل تنظیم کن.
- `No Unicode font found`: مقدار `FONT_PATH` را روی یک فایل TTF معتبر بگذار.
- حروف فارسی جدا هستند: Pillow باید پشتیبانی RAQM داشته باشد؛ در Python اجرا کن: `python -c "from PIL import features; print(features.check('raqm'))"`.
- خطای API: کلید، آدرس پایه و لاگ مدل انتخاب‌شده را بررسی کن. خطاهای 429/503 از سرویس upstream می‌آیند و با عوض کردن مدل یا ارائه‌دهنده ممکن است رفع شوند.
