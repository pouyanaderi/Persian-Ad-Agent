# Persian Ad Agent

A Persian advertising video generator built with FastAPI, Pillow and FFmpeg, with a pluggable multi-provider AI layer.

## Features
- Accepts a product image and a natural-language campaign brief.
- Uses FreeLLMAPI as the recommended unified gateway for free-tier chat, vision and image-to-video providers.
- FreeLLMAPI chat/vision generates Persian ad copy and a visual prompt from both the brief and uploaded image.
- FreeLLMAPI `/v1/videos/generations` can generate an MP4 using the uploaded image, prompt, duration and aspect ratio when an enabled video provider supports those inputs.
- Optional direct OpenAI, Google Gemini, Groq, OpenRouter and Replicate adapters remain available.
- Keeps the local FFmpeg renderer as a no-API fallback.
- Supports vertical 9:16 and horizontal 16:9 output.

## FreeLLMAPI setup
1. Install and run [FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi) locally (Windows desktop app or Docker).
2. In its dashboard, add provider API keys/free-tier accounts, enable chat/vision models and at least one compatible video model, and copy the unified API key.
3. Copy `.env.example` to `.env` and set `FREELLMAPI_API_KEY`. The default gateway URL is `http://localhost:3001/v1`.
4. In Persian Ad Agent, select **FreeLLMAPI** for both text and video providers.

Example configuration:
```env
FREELLMAPI_BASE_URL=http://localhost:3001/v1
FREELLMAPI_API_KEY=freellmapi-your-unified-key
FREELLMAPI_TEXT_MODEL=auto:smart
FREELLMAPI_VIDEO_MODEL=auto
```

FreeLLMAPI is a router, not an unlimited free inference host. Free-tier usage depends on upstream provider quotas, availability, accepted terms, and enabled models. Some providers require their own API keys. Video generation is not guaranteed for every account/model; enable a compatible video provider in FreeLLMAPI Models → Video. Its video route may take up to five minutes and returns MP4 bytes.

## Local setup (Windows PowerShell)
```powershell
cd persian-ad-agent
python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Never commit real API keys.