# Rebuild notes

This branch replaces the previous implementation with a clean local-first baseline.

## Main changes
- Replaced the corrupted video renderer with a Pillow poster compositor and FFmpeg zoompan encoder.
- Reorganized API handling and image validation in `app/main.py`.
- Kept a deterministic local copywriting fallback.
- Added optional OpenAI-compatible text providers and bounded FreeLLMAPI multimodal model probing.
- Kept Replicate as a separately configured image-to-video option.
- Added tests for copywriting, JSON parsing, video helpers, and API endpoints.
- Added Windows setup documentation and repository-root GitHub Actions CI.

## Test commands
Run from this directory:

```powershell
python -m pip install -r requirements.txt
pytest -q
```

A real local MP4 smoke test additionally requires FFmpeg and a usable Unicode TTF font.
