# Persian Ad Agent

A local-first Persian product advertising video generator. The rebuilt application lives in [`persian-ad-agent/`](persian-ad-agent/).

## What works
- Persian RTL web interface for uploading a product image and campaign brief.
- Local MP4 generation with Pillow + FFmpeg; no API key is required for this mode.
- Optional FreeLLMAPI text/vision integration with bounded model probing, logs, and last-known-good model persistence.
- Optional OpenAI, Groq, and OpenRouter text providers.
- Free-first video routing through the FreeLLMAPI Desktop video endpoint (requires explicit confirmation that its configured routes are free).
- Replicate image-to-video is disabled by default and requires explicit paid-provider opt-in.
- Automatic mode never falls back to a paid provider; if no verified free provider is configured, it returns a clear error.
- Local FFmpeg output is a still-image animation, not AI-generated motion.
- UTF-8 SRT subtitles, automated tests, and GitHub Actions CI.

## Windows quick start
```powershell
cd persian-ad-agent
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000. Install FFmpeg and a Persian TTF font (Vazirmatn or Tahoma) before generating a local video.

Detailed instructions: [Windows guide](persian-ad-agent/README-WINDOWS.md). Provider configuration: [AI video guide](persian-ad-agent/AI_VIDEO_GUIDE.md).

Run tests from the application directory:
```powershell
cd persian-ad-agent
pytest -q
```

**Security:** keep real credentials in your local `.env`; never commit API keys. The local web app is not intended to be exposed publicly without authentication.
