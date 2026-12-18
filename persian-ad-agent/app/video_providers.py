"""Video provider adapters with an explicit free-only safety gate.

FreeLLMAPI's CogVideoX Flash route is selected explicitly. The app only uses
this route in auto mode after the operator confirms the free catalog setting.
"""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
import tempfile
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


async def generate_freellmapi_video(
    image_path: str | Path,
    prompt: str,
    duration: int,
    aspect: str,
    output_path: str | Path,
) -> Path:
    """Generate a CogVideoX Flash background, then composite the supplied product image.

    NovAI's tested CogVideoX Flash route is text-to-video only: it accepts a
    five-second landscape request and rejects image, portrait, and custom
    duration inputs. Keep the product image in the final ad by compositing it
    over the generated AI background locally rather than sending an invalid
    image data URI to the gateway.
    """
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
    if model != DEFAULT_FREE_VIDEO_MODEL:
        raise RuntimeError(
            f"The FreeLLMAPI adapter currently supports only {DEFAULT_FREE_VIDEO_MODEL}; "
            f"configured model is {model!r}."
        )
    if aspect not in {"9:16", "16:9"}:
        raise ValueError("aspect must be 9:16 or 16:9")
    source_image = Path(image_path)
    if not source_image.is_file():
        raise FileNotFoundError(f"Product image not found: {source_image}")

    # NovAI's CogVideoX Flash adapter accepts exactly five seconds of
    # landscape text-to-video. Do not send unsupported image/aspect/duration
    # fields: FreeLLMAPI validates image as an HTTPS URL and NovAI rejects it.
    payload: dict[str, Any] = {"model": model, "prompt": prompt, "duration": 5}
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
        if response.is_error:
            detail = response.text[:1200]
            raise RuntimeError(
                f"FreeLLMAPI video request failed (HTTP {response.status_code}): {detail}"
            )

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

    # The model animates the prompt-generated scene. The product photo is
    # composited into the finished AI video locally; it is not model-conditioned.
    ffmpeg_bin = os.getenv("FFMPEG_BIN", "ffmpeg")
    executable = shutil.which(ffmpeg_bin) if not Path(ffmpeg_bin).is_file() else ffmpeg_bin
    if not executable:
        raise RuntimeError(f"FFmpeg executable not found: {ffmpeg_bin}")
    width, height = (720, 1280) if aspect == "9:16" else (1280, 720)
    product_width = int(width * (0.42 if aspect == "9:16" else 0.30))
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="persian-ad-ai-") as temp_dir:
        background = Path(temp_dir) / "ai-background.mp4"
        background.write_bytes(data)
        command = [
            str(executable), "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(background), "-i", str(source_image),
            "-filter_complex",
            (
                f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height},setsar=1[bg];"
                f"[1:v]scale={product_width}:-1:force_original_aspect_ratio=decrease[product];"
                "[bg][product]overlay=x=(W-w)/2:y=H-h-48:eof_action=repeat,format=yuv420p[v]"
            ),
            "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "medium",
            "-crf", "23", "-movflags", "+faststart", str(output),
        ]
        result = subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
        if result.returncode:
            raise RuntimeError(f"FFmpeg product-image composition failed: {(result.stderr or result.stdout)[-2000:]}")
    final_data = output.read_bytes()
    if len(final_data) < 12 or final_data[4:8] != b"ftyp":
        raise RuntimeError("FFmpeg did not create a valid composed MP4")
    logger.info(
        "FreeLLMAPI generated %s background and composited product image: %s (%d bytes)",
        model, output, len(final_data),
    )
    return output
