# AI providers and image-to-video

The app keeps its local FFmpeg renderer and adds optional remote AI providers.

## Text and creative direction
Choose one in the UI:
- OpenAI: `OPENAI_API_KEY`, optional `OPENAI_MODEL`
- Google Gemini: `GEMINI_API_KEY`, optional `GEMINI_MODEL`
- Groq: `GROQ_API_KEY`, optional `GROQ_MODEL`
- OpenRouter: `OPENROUTER_API_KEY`, optional `OPENROUTER_MODEL`
- Local: deterministic copywriting, no API key

The selected text model returns Persian headline/caption plus an English visual prompt. The prompt explicitly instructs the video model to preserve the product's identity, packaging, logo and colors.

## Video generation
Choose `AI Image-to-Video (Replicate)` and set:
- `REPLICATE_API_TOKEN`
- `REPLICATE_VIDEO_MODEL` (a Replicate model slug that supports image-to-video)
- `REPLICATE_VIDEO_IMAGE_FIELD` (the image input field required by that model; default: `first_frame_image`)

Replicate model input schemas differ. If your selected model uses another image field name, set it in the environment. The adapter sends prompt and the image data URI by default. Set `REPLICATE_VIDEO_DURATION_FIELD` and/or `REPLICATE_VIDEO_ASPECT_FIELD` to the exact input field names only if your chosen model supports those inputs. Replicate model input schemas differ, so check the selected model's published schema.

The endpoint returns a job status URL; the browser polls it until Replicate reports success/failure. The generated video is hosted at the URL returned by Replicate. Local FFmpeg mode continues to return a local MP4 and SRT.

## Setup
Copy `.env.example` to `.env`, configure keys, then start the app as usual. Never commit real API keys. Remote providers charge according to their own pricing and may retain uploaded images under their own terms.
