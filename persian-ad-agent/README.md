# Persian Ad Agent

ابزار محلی و قابل توسعه برای ساخت ویدیوی تبلیغاتی محصول از روی تصویر و توضیح فارسی.

## قابلیت‌ها
- رابط وب فارسی و راست‌چین
- ساخت ویدیو MP4 محلی با Pillow و FFmpeg (افکت حرکت دوربین Ken Burns)
- تولید تیتر، کپشن و پرامپت به‌صورت محلی، بدون API
- اتصال اختیاری به FreeLLMAPI Desktop برای تولید متن و تحلیل تصویر
- انتخاب خودکار و محدود مدل‌های FreeLLMAPI، ثبت لاگ و ذخیره آخرین مدل موفق
- اتصال اختیاری به Replicate برای image-to-video
- خروجی زیرنویس SRT با UTF-8
- تست خودکار و CI در GitHub Actions

## اجرای سریع در Windows

نیازمندی‌ها: Python 3.11+ و FFmpeg در PATH.

```powershell
cd persian-ad-agent
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```

سپس به http://127.0.0.1:8000 برو. برای تست سلامت: http://127.0.0.1:8000/health

اگر PowerShell اجازه فعال‌سازی نداد:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## فونت فارسی و FFmpeg
FFmpeg باید با دستور `ffmpeg -version` در ترمینال شناخته شود. برای فونت فارسی، Vazirmatn یا Tahoma نصب کن و مسیر فایل TTF را در `FONT_PATH` داخل فایل .env قرار بده. Pillow باید با پشتیبانی RAQM نصب شده باشد تا متن فارسی به‌درستی شکل‌دهی شود.

## استفاده از FreeLLMAPI
1. FreeLLMAPI Desktop را اجرا کن.
2. آدرس پیش‌فرض: `http://127.0.0.1:31415/v1`.
3. کلید یکپارچه را در `FREELLMAPI_API_KEY` در فایل .env قرار بده.
4. در رابط وب، ارائه‌دهنده متن را روی FreeLLMAPI بگذار.
5. مدل‌های در دسترس از `/v1/models` خوانده می‌شوند. سیستم حداکثر به تعداد تعیین‌شده در `FREELLMAPI_MAX_MODEL_ATTEMPTS` مدل را با درخواست واقعی آزمایش می‌کند و مدل موفق را ذخیره می‌کند.

نکته: فهرست شدن یک مدل در /models تضمین نمی‌کند که upstream آن در دسترس باشد یا ورودی تصویر را پشتیبانی کند. نتیجه واقعی در لاگ ترمینال ثبت می‌شود. این مکانیزم فقط مدل متن/تصویر را انتخاب می‌کند؛ تولید ویدیوی AI یک قابلیت جداگانه است.

## ارائه‌دهنده ویدیو
- `local`: خروجی MP4 از تصویر ثابت با حرکت آرام دوربین؛ بدون API و بدون هزینه مدل.
- `replicate`: ارسال تصویر و پرامپت به مدل image-to-video انتخاب‌شده در Replicate؛ نیازمند کلید و احتمالاً هزینه مصرف.
- `freellmapi`: مسیر رایگان CogVideoX Flash در NovAI فقط text-to-video پنج‌ثانیه‌ای و افقی است؛ برنامه پس‌زمینه AI را می‌سازد و تصویر محصول را با FFmpeg روی خروجی نهایی ترکیب می‌کند. این مسیر image-to-video واقعی نیست و تصویر به خود مدل داده نمی‌شود.

## تست
```powershell
pytest -q
```

## تنظیمات
همه تنظیمات در `.env.example` مستند شده‌اند. فایل واقعی `.env` نباید commit شود. خروجی‌ها در `data/jobs` ذخیره می‌شوند.

## محدودیت‌ها
- حالت محلی از یک تصویر و متن، ویدیوی متحرک ساده تولید می‌کند؛ ویدیوی مولد جدید نیست.
- تولید ویدیوی AI به سرویس خارجی و اعتبار API نیاز دارد.
- نسخه فعلی برای اجرای محلی طراحی شده و احراز هویت عمومی ندارد؛ بدون افزودن authentication روی اینترنت منتشر نشود.
