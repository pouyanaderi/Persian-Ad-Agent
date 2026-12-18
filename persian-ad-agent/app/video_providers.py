"""Video provider adapters with an explicit free-only safety gate.

FreeLLMAPI's CogVideoX Flash route is selected explicitly. The app only uses
this route in auto mode after the operator confirms the free catalog setting.
"""
from __future__ import annotations

import base64
import logging
import os
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger("persian_ad_agent.video_providers")
DEFAULT_FREE_VIDEO_MODEL = "cogvideox-flash"


def _truthy(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


def configured_free_video_model() -> str:
    """Return the explicitly configured free model, defaulting to CogVideoX Flash."""
    return (os.getenv("FREELLMAPI_VIDEO_MODEL") or DEFAULT_FREE_VIDEO_MODEL).strip()


def free_video_provider_ready() -> bool:
    return (
        _truthy("FREELLMAPI_VIDEO_ENABLED")
        and _truthy("FREELLMAPI_VIDEO_FREE_ONLY")
        and bool((os.getenv("FREELLMAPI_API_KEY") or os.getenv("FREELLM_API_KEY") or "").strip())
    )


def available_video_providers() -> list[dict[str, Any]]:
    return [
        {
            "id": "auto",
            "name": "Automatic (free providers only)",
            "available": free_video_provider_ready(),
        },
        {"id": "local", "name": "Local FFmpeg (still-image animation)", "available": True},
        {
            "id": "freellmapi",
            "name": "FreeLLMAPI — CogVideoX Flash (5 free videos/day)",
            "available": free_video_provider_ready(),
            "model": configured_free_video_model(),
            "free_daily_limit": 5,
        },
        {
            "id": "replicate",
            "name": "Replicate (paid; explicit opt-in)",
            "available": _truthy("REPLICATE_VIDEO_ALLOW_PAID")
            and bool(os.getenv("REPLICATE_API_TOKEN", "").strip()),
            "paid": True,
        },
    ]


def _image_data_uri(image_path: str | Path) -> str:
    path = Path(image_path)
    mime = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }.get(path.suffix.lower())
    if not mime:
        raise ValueError("Unsupported image format for image-to-video")
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


async def generate_freellmapi_video(
    image_path: str | Path,
    prompt: str,
    duration: int,
    aspect: str,
    output_path: str | Path,
) -> Path:
    if not _truthy("FREELLMAPI_VIDEO_ENABLED"):
        raise RuntimeError("FreeLLMAPI video is disabled. Set FREELLMAPI_VIDEO_ENABLED=true to enable it.")
    if not _truthy("FREELLMAPI_VIDEO_FREE_ONLY"):
        raise RuntimeError(
            "Free-only safety check failed. Confirm the FreeLLMAPI video catalog contains only free routes, "
            "then set FREELLMAPI_VIDEO_FREE_ONLY=true."
        )

    base = os.getenv("FREELLMAPI_BASE_URL", "http://127.0.0.1:31415/v1").rstrip("/")
    key = (os.getenv("FREELLMAPI_API_KEY") or os.getenv("FREELLM_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("FREELLMAPI_API_KEY is not configured")

    model = configured_free_video_model()
    if not model:
        raise RuntimeError("FREELLMAPI_VIDEO_MODEL cannot be empty")
    payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "duration": int(duration),
        "aspect_ratio": aspect,
        "image": _image_data_uri(image_path),
    }

    timeout = httpx.Timeout(
        float(os.getenv("FREELLMAPI_VIDEO_TIMEOUT_SECONDS", "900")),
        connect=20.0,
    )
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            f"{base}/videos/generations",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json=payload,
        )
        response.raise_for_status()

    content_type = response.headers.get("content-type", "").lower()
    data = response.content
    if not data:
        raise RuntimeError("FreeLLMAPI returned an empty video response")
    if "json" in content_type:
        detail = response.text[:1200]
        raise RuntimeError(f"FreeLLMAPI returned JSON instead of an MP4 file: {detail}")
    if len(data) < 12 or data[4:8] != b"ftyp":
        raise RuntimeError(
            f"FreeLLMAPI response is not a valid MP4 (content-type: {content_type or 'unknown'})"
        )

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    logger.info("FreeLLMAPI generated MP4 with %s: %s (%d bytes)", model, output, len(data))
    return output
