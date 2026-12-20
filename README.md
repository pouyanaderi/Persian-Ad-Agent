# Persian Ad Agent

A local-first Persian product advertising video generator. The application source is in [`persian-ad-agent/`](persian-ad-agent/).

## Features

- Persian, right-to-left web interface for uploading a product image and writing a campaign brief.
- Local MP4 rendering with Pillow and FFmpeg, including a slow Ken Burns camera effect.
- Local copy and prompt generation with no API key.
- Optional FreeLLMAPI Desktop integration for text and image analysis, plus optional OpenAI, Groq, OpenRouter, and Replicate integrations.
- UTF-8 SRT subtitles. Generated jobs are saved under `persian-ad-agent/data/jobs`.

## Run on Windows

Install Python **3.11 or newer** and Git. Install FFmpeg and make sure this command works in PowerShell if you want local MP4 rendering:

```powershell
ffmpeg -version
```

Clone the repository if needed, then open PowerShell in the folder containing this README:

```powershell
git clone https://github.com/pouyanaderi/Persian-Ad-Agent.git
cd .\Persian-Ad-Agent
```

If you already cloned it, just `cd` to the repository folder. Then run:

```powershell
cd .\persian-ad-agent
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

When Uvicorn says it is running, open [http://127.0.0.1:8000](http://127.0.0.1:8000). Keep PowerShell open while using the app; press **Ctrl+C** there to stop the server.

### If port 8000 is unavailable

Windows may deny access to port 8000 or another process may already be using it. Start the app on port 8001 instead:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Then open [http://127.0.0.1:8001](http://127.0.0.1:8001).

## First local video

In the web interface, upload a JPG, PNG, or WEBP product image (up to 15 MB), enter a Persian campaign brief, and choose local text and local video providers first. Select a duration from 4 to 20 seconds and an aspect ratio of 9:16 or 16:9. The local video mode animates the still image; it does not generate new AI motion. Download the resulting MP4 and SRT from the page.

For Persian text rendering, install a TTF font such as Vazirmatn or Tahoma and set its path in `FONT_PATH` inside `.env`, for example:

```dotenv
FONT_PATH=C:/Windows/Fonts/tahoma.ttf
```

The font path must point to a real TTF file. Pillow needs RAQM support for correct Persian shaping.

## Optional AI providers

The app can run locally without AI credentials. Configure only the providers you intend to use in `.env`; variable names and defaults are documented in [`.env.example`](persian-ad-agent/.env.example). Never commit real API keys.

### FreeLLMAPI text and image analysis

Start FreeLLMAPI Desktop, then configure:

```dotenv
FREELLMAPI_BASE_URL=http://127.0.0.1:31415/v1
FREELLMAPI_API_KEY=YOUR_UNIFIED_KEY
FREELLMAPI_TEXT_MODEL=auto
```

Choose FreeLLMAPI as the text provider in the web interface. The app reads available model IDs from `/models` and makes a bounded number of real requests (default 6; maximum 12). A model is saved as successful only after a valid response. Model availability does not guarantee that its upstream quota is available or that it supports images; failures are written to the application logs.

### Video providers

- `local`: creates a simple animated MP4 from the still image with FFmpeg; no API key or model charge.
- `freellmapi`: the documented NovAI CogVideoX Flash route is text-to-video, five seconds, landscape. The app composites the product image onto the generated video, so the model itself does not receive the image.
- `replicate`: submits the image and prompt to the configured Replicate image-to-video model. This needs a Replicate token and may incur charges. Model input fields differ; check the model schema and configure `REPLICATE_VIDEO_MODEL`, `REPLICATE_VIDEO_IMAGE_FIELD`, `REPLICATE_VIDEO_DURATION_FIELD`, and `REPLICATE_VIDEO_ASPECT_FIELD` as needed.

Automatic mode does not fall back to a paid provider. For setup details, see the [AI video guide](persian-ad-agent/AI_VIDEO_GUIDE.md). Remote services may charge for use; verify their pricing and configuration before submitting a generation.

## Troubleshooting

- **`WinError 10013` on port 8000:** use the port 8001 command above.
- **`ffmpeg is not recognized`:** add FFmpeg's `bin` directory to PATH, reopen PowerShell, and check `ffmpeg -version`. You can also configure `FFMPEG_BIN` in `.env`.
- **`No Unicode font found`:** set `FONT_PATH` to a valid installed TTF file.
- **Persian letters appear disconnected:** check Pillow's RAQM support with `python -c "from PIL import features; print(features.check('raqm'))"`.
- **Provider/API errors:** check the API key, base URL, provider logs, and upstream quota. HTTP 429 or 503 responses come from the upstream service.

## Run tests

From the repository root:

```powershell
cd .\persian-ad-agent
.\.venv\Scripts\python.exe -m pytest -q
```

**Security:** this local web app has no public authentication. Do not expose it to the internet without adding authentication.
