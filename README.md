# Persian Ad Agent

A Persian advertising video generator built with FastAPI, Pillow and FFmpeg, with optional multi-provider AI integrations.

## What it does
- Accepts a product image and a natural-language campaign brief.
- Generates Persian ad copy and an image-to-video prompt with OpenAI, Google Gemini, Groq or OpenRouter.
- Generates a video from the uploaded image through a configurable Replicate image-to-video model.
- Keeps the original local FFmpeg renderer as a no-API fallback.
- Supports vertical 9:16 and horizontal 16:9 output, plus local SRT subtitles.

## Quick start
See [the application README](persian-ad-agent/README.md) for local setup. Configure provider credentials in `persian-ad-agent/.env` using [the environment template](persian-ad-agent/.env.example).

Detailed AI provider and Replicate model configuration: [AI video guide](persian-ad-agent/AI_VIDEO_GUIDE.md).

**Important:** remote AI providers require their own API keys and may charge for generation. Replicate model input fields differ; choose an image-to-video model and set its image input field accordingly. Never commit API keys.
