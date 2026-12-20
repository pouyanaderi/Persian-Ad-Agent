# Persian Ad Agent

A local-first Persian product advertising video generator. The application source lives in [`persian-ad-agent/`](persian-ad-agent/).

## Features

- Persian RTL web interface for uploading a product image and campaign brief.
- Local MP4 generation with Pillow and FFmpeg; no API key is required for this mode.
- Optional AI integrations for text, image analysis, and video generation. Review the provider guides and costs before enabling a remote provider.
- UTF-8 SRT subtitles and automated tests.

## Run on Windows

Install **Python 3.11 or newer** and **Git**. Install FFmpeg and make sure `ffmpeg -version` works in PowerShell if you want to generate local MP4 videos.

Open PowerShell in the repository folder (the folder containing this README), then run:

```powershell
cd .\persian-ad-agent
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

When Uvicorn reports that it is running, open [http://127.0.0.1:8000](http://127.0.0.1:8000). Keep the PowerShell window open while using the app. Press **Ctrl+C** in that window to stop it.

The `.env` file is optional for local generation. Edit it only if you want to configure AI providers; follow the comments in `.env.example` and the provider details in [AI video guide](persian-ad-agent/AI_VIDEO_GUIDE.md). Remote providers may charge for use. Never commit API keys.

More Windows setup details, including FFmpeg and font setup, are in the [Windows guide](persian-ad-agent/README-WINDOWS.md).

## Run tests

From the repository folder:

```powershell
cd .\persian-ad-agent
.\.venv\Scripts\python.exe -m pytest -q
```

**Security:** the local web app is not intended to be exposed publicly without authentication.
