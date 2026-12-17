# AI providers and image-to-video

## Recommended: FreeLLMAPI (free-tier aggregator)

FreeLLMAPI provides one OpenAI-compatible local gateway for chat, vision, image and video routes. The Persian Ad Agent uses it for both campaign copy/visual analysis and image-to-video generation.

1. Install and start FreeLLMAPI: https://github.com/tashfeenahmed/freellmapi
2. Open its dashboard at http://localhost:3001.
3. Add provider keys/accounts that offer free tiers. Enable at least one chat model with vision support and one image-to-video model under Models → Video.
4. Copy the unified API key from the FreeLLMAPI dashboard.
5. Set these values in `.env`:
   - `FREELLMAPI_BASE_URL=http://localhost:3001/v1`
   - `FREELLMAPI_API_KEY=...`
   - `FREELLMAPI_TEXT_MODEL=auto:smart`
   - `FREELLMAPI_VIDEO_MODEL=auto`
6. Select FreeLLMAPI for both text and video providers in the web interface.

The text request uses `POST /v1/chat/completions` with the uploaded image as a base64 data URL in an OpenAI-style `image_url` content block. The video request uses `POST /v1/videos/generations` with `prompt`, `image`, `duration` and `aspect_ratio`. The app expects the video endpoint to return MP4 bytes.

**Cost and availability:** FreeLLMAPI is a router, not an unlimited free inference host. Free-tier usage depends on the upstream providers' quotas, availability, account requirements and terms. Some providers require their own API keys. Video support is provider/model-dependent; the router cannot guarantee a free video model is enabled or has remaining quota. A local FFmpeg fallback remains available but only animates the still image; it does not create AI-generated motion.

## Other providers
The app also retains optional direct OpenAI, Google Gemini, Groq, OpenRouter and Replicate adapters. Configure their API keys in `.env` only if you choose those providers.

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
