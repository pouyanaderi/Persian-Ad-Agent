"""FastAPI application for Persian Ad Agent."""
from __future__ import annotations

import json
import logging
import os
import shutil
import uuid
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError

from .ai import create_replicate_video, get_replicate_prediction, make_ai_copy
from .copywriting import make_copy
from .video import render_video
from .video_providers import available_video_providers, free_video_provider_ready, generate_freellmapi_video

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper(),
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("persian_ad_agent")

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", "./data/jobs")).resolve()
MAX_UPLOAD_BYTES = max(1, int(os.getenv("MAX_UPLOAD_MB", "15"))) * 1024 * 1024
FFMPEG_BIN = os.getenv("FFMPEG_BIN", "ffmpeg")
FONT_PATH = os.getenv("FONT_PATH") or None
ALLOWED_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
TEXT_PROVIDERS = {"local", "freellmapi", "openai", "groq", "openrouter", "freeai"}
VIDEO_PROVIDERS = {"auto", "local", "freellmapi", "replicate", "prompt_only"}

app = FastAPI(title="Persian Ad Agent", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (APP_DIR / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": "Persian Ad Agent", "version": "1.1.0"}


@app.get("/api/video-providers")
def video_providers() -> dict[str, list[dict[str, object]]]:
    """Report configured providers without exposing credentials."""
    return {"providers": available_video_providers()}


def _job_path(job_id: str, filename: str) -> Path:
    if len(job_id) != 32 or not job_id.isalnum():
        raise HTTPException(status_code=400, detail="Invalid job id")
    path = DATA_DIR / job_id / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Requested job file was not found")
    return path


def _creative_brief(copy: dict[str, str], duration: int, aspect: str, audio_mode: str) -> str:
    title = copy["headline"]
    caption = copy["caption"]
    prompt = copy["video_prompt"]
    voice = copy.get("voiceover", "").strip() or (caption if audio_mode in {"auto", "voiceover"} else "بدون گفتار")
    dialogue = copy.get("dialogue", "").strip() or "دیالوگ ندارد"
    shots = copy.get("shot_list", "").strip() or "از نمای معرفی محصول، جزئیات و نمای پایانی دعوت به اقدام استفاده کن."
    negative = copy.get("negative_prompt", "").strip() or (
        "Do not alter product identity, logo, label, package, shape or colors. "
        "No invented claims, garbled text, watermark or distorted objects."
    )
    return f"""بسته آماده تولید ویدیوی تبلیغاتی
=================================

مشخصات خروجی
- مدت: {duration} ثانیه
- نسبت تصویر: {aspect}
- حالت صدا: {audio_mode}
- تیتر فارسی: {title}
- کپشن: {caption}

پرامپت اصلی برای مدل ویدیو (انگلیسی)
-----------------------------------
{prompt}

پلان‌ها و زمان‌بندی
------------------
{shots}

گفتار یا نریشن فارسی
--------------------
{voice}

دیالوگ
------
{dialogue}

متن پیشنهادی روی تصویر
----------------------
{title}
{caption}

مواردی که مدل نباید انجام دهد (Negative prompt)
------------------------------------------------
{negative}

یادآوری: اگر مدل ویدیویی‌ات ورودی‌های جداگانه برای پرامپت، نریشن و Negative prompt دارد، هر بخش را جداگانه وارد کن. اگر فقط یک کادر دارد، همه بخش‌های مرتبط را به پرامپت اصلی اضافه کن.
"""


@app.post("/api/generate")
async def generate(
    image: UploadFile = File(...),
    description: str = Form(..., min_length=3, max_length=1200),
    headline: str = Form(""),
    cta: str = Form("برای سفارش و اطلاعات بیشتر"),
    duration: int = Form(8, ge=4, le=20),
    aspect: str = Form("9:16"),
    text_provider: str = Form("local"),
    video_provider: str = Form("auto"),
    audio_mode: str = Form("auto"),
) -> dict[str, str]:
    if aspect not in {"9:16", "16:9"}:
        raise HTTPException(status_code=400, detail="aspect must be 9:16 or 16:9")
    if audio_mode not in {"auto", "voiceover", "dialogue", "no_voice"}:
        raise HTTPException(status_code=400, detail=f"Unsupported audio mode: {audio_mode}")
    if text_provider not in TEXT_PROVIDERS:
        raise HTTPException(status_code=400, detail=f"Unsupported text provider: {text_provider}")
    if video_provider not in VIDEO_PROVIDERS:
        raise HTTPException(status_code=400, detail=f"Unsupported video provider: {video_provider}")

    raw = await image.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"Image exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit")
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded image is empty")

    job_id = uuid.uuid4().hex
    job_dir = DATA_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=False)
    source = job_dir / "upload"
    source.write_bytes(raw)
    try:
        with Image.open(source) as opened:
            opened.verify()
        with Image.open(source) as opened:
            extension = ALLOWED_FORMATS.get((opened.format or "").upper())
        if not extension:
            raise HTTPException(status_code=415, detail="Only JPEG, PNG and WEBP images are supported")
        image_path = job_dir / f"product{extension}"
        source.replace(image_path)

        if text_provider == "local":
            copy = make_copy(description, headline or None, cta, audio_mode, duration, aspect)
        else:
            copy = await make_ai_copy(text_provider, description, headline or None, cta, str(image_path), audio_mode, duration, aspect)

        subtitle_path = job_dir / "subtitles.srt"
        selected_video_provider = video_provider
        if selected_video_provider == "prompt_only":
            brief_text = _creative_brief(copy, duration, aspect, audio_mode)
            (job_dir / "creative-brief.txt").write_text(brief_text, encoding="utf-8")
            return {
                "job_id": job_id,
                "message": "بسته تولید ویدیو آماده است.",
                "creative_brief_url": f"/api/jobs/{job_id}/creative-brief",
                "brief_text": brief_text,
                "headline": copy["headline"],
                "caption": copy["caption"],
                "mode": "prompt-package",
            }
        if selected_video_provider == "auto":
            if not free_video_provider_ready():
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "No verified free AI video provider is enabled. Configure FreeLLMAPI with a free-only "
                        "video catalog and set FREELLMAPI_VIDEO_ENABLED=true and FREELLMAPI_VIDEO_FREE_ONLY=true. "
                        "No paid provider was called."
                    ),
                )
            selected_video_provider = "freellmapi"

        if selected_video_provider == "freellmapi":
            output = job_dir / "advertisement.mp4"
            await generate_freellmapi_video(
                str(image_path), copy["video_prompt"], duration, aspect, output
            )
            return {
                "job_id": job_id,
                "message": "AI background video created; product image composited locally. CogVideoX Flash output is 5 seconds.",
                "video_url": f"/api/jobs/{job_id}/video",
                "headline": copy["headline"],
                "caption": copy["caption"],
                "mode": "freellmapi-ai-background-product-overlay",
                "provider": "freellmapi",
            }

        if selected_video_provider == "replicate":
            if os.getenv("REPLICATE_VIDEO_ALLOW_PAID", "false").strip().lower() not in {"1", "true", "yes", "on"}:
                raise HTTPException(
                    status_code=403,
                    detail="Replicate may incur charges. Set REPLICATE_VIDEO_ALLOW_PAID=true to explicitly enable it.",
                )
            prediction = await create_replicate_video(str(image_path), copy["video_prompt"], duration, aspect)
            metadata = {
                "provider": "replicate",
                "prediction_id": prediction.get("id"),
                "status": prediction.get("status", "starting"),
                "headline": copy["headline"],
                "caption": copy["caption"],
            }
            (job_dir / "job.json").write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
            return {
                "job_id": job_id,
                "status": metadata["status"],
                "status_url": f"/api/jobs/{job_id}/status",
                "headline": copy["headline"],
                "caption": copy["caption"],
                "mode": "replicate-image-to-video",
            }

        output = job_dir / "advertisement.mp4"
        render_video(image_path, output, subtitle_path, copy["headline"], copy["caption"],
                     duration=duration, aspect=aspect, ffmpeg_bin=FFMPEG_BIN, font_path=FONT_PATH)
        if not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError("Renderer did not create an MP4 file")
        logger.info("Created local video job %s", job_id)
        return {
            "job_id": job_id,
            "message": "Video created successfully",
            "video_url": f"/api/jobs/{job_id}/video",
            "subtitle_url": f"/api/jobs/{job_id}/subtitles",
            "headline": copy["headline"],
            "caption": copy["caption"],
            "mode": "local-ken-burns",
        }
    except HTTPException:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise
    except (UnidentifiedImageError, OSError) as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        logger.exception("Invalid image upload")
        raise HTTPException(status_code=400, detail=f"Image could not be processed: {exc}") from exc
    except Exception as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        logger.exception("Generation failed")
        raise HTTPException(status_code=502, detail=f"Generation failed: {exc}") from exc


@app.get("/api/jobs/{job_id}/status")
async def job_status(job_id: str) -> dict[str, str | None]:
    metadata_path = _job_path(job_id, "job.json")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if metadata.get("provider") != "replicate":
        raise HTTPException(status_code=400, detail="This job does not use an asynchronous status provider")
    try:
        prediction = await get_replicate_prediction(metadata["prediction_id"])
    except Exception as exc:
        logger.exception("Could not retrieve Replicate status for %s", job_id)
        raise HTTPException(status_code=502, detail=f"Could not retrieve video status: {exc}") from exc
    status = prediction.get("status", metadata.get("status", "unknown"))
    metadata["status"] = status
    output = prediction.get("output")
    video_url = output[0] if isinstance(output, list) and output else output if isinstance(output, str) else None
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
    return {
        "status": str(status),
        "video_url": video_url,
        "error": str(prediction.get("error")) if prediction.get("error") else None,
        "headline": metadata.get("headline"),
        "caption": metadata.get("caption"),
    }


@app.get("/api/jobs/{job_id}/video")
def download_video(job_id: str) -> FileResponse:
    return FileResponse(_job_path(job_id, "advertisement.mp4"), media_type="video/mp4",
                        filename="persian-ad.mp4")


@app.get("/api/jobs/{job_id}/creative-brief")
def download_creative_brief(job_id: str) -> FileResponse:
    return FileResponse(_job_path(job_id, "creative-brief.txt"), media_type="text/plain; charset=utf-8",
                        filename="video-prompt-package-fa.txt")


@app.get("/api/jobs/{job_id}/subtitles")
def download_subtitles(job_id: str) -> FileResponse:
    return FileResponse(_job_path(job_id, "subtitles.srt"), media_type="application/x-subrip; charset=utf-8",
                        filename="subtitles-fa.srt")
