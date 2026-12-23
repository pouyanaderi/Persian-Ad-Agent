# AI providers

## Local-first workflow
The recommended first test is fully local:
- Text: `local`
- Video: `local`
- FFmpeg must be installed and available on PATH.
This mode does not call external AI services.

## FreeLLMAPI text + image
Set `FREELLMAPI_BASE_URL=http://127.0.0.1:31415/v1` and the unified gateway key in `FREELLMAPI_API_KEY`. The application fetches model IDs from `/models`, then tries a bounded list with a real multimodal chat-completion request. A model is saved only after a successful response with valid JSON. Failures such as 429, 503, unsupported image input, and malformed output are logged.

The automatic selector is intentionally bounded by `FREELLMAPI_MAX_MODEL_ATTEMPTS` (default 6, maximum 12). It is not a guarantee that a provider's upstream quota is available.

## Replicate image-to-video
Set `REPLICATE_API_TOKEN` and configure `REPLICATE_VIDEO_MODEL`. The model's input field names vary; `REPLICATE_VIDEO_IMAGE_FIELD`, `REPLICATE_VIDEO_DURATION_FIELD`, and `REPLICATE_VIDEO_ASPECT_FIELD` allow model-specific configuration. Check the selected model's Replicate schema before changing these values.

## Security
Never commit real API keys. Use a local `.env` file; it is ignored by Git.

## FreeAI text generation
Set `FREEAI_API_KEY` in your local `.env` file. The application uses `FREEAI_BASE_URL` (default `https://www.freeai.com/api/v1`) and `FREEAI_MODEL` (default `auto/coding:free`) for OpenAI-compatible chat completions. Select **FreeAI** as the text provider in the web interface. This configures copy and prompt generation; it does not generate video.

## Leonardo MCP in Codex
To register Leonardo with the Codex CLI, run:

```powershell
codex mcp add leonardo-ai --url https://mcp.leonardo.ai/v2/mcp
```

This adds Leonardo as a tool available to Codex. The app's current video provider interface does not call MCP tools, so this command alone does not connect Leonardo video generation to the web app. Leonardo authentication and any account limits are handled by its MCP service.
