from __future__ import annotations
import json, os, uuid, shutil
from dotenv import load_dotenv

load_dotenv()
from pathlib import Path
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from .copywriting import make_copy
from .ai import make_ai_copy, create_replicate_video, get_replicate_prediction, make_freeapi_copy, create_freeapi_video
from .video import render_video

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", "./data/jobs")).resolve()
MAX_UPLOAD = int(os.getenv("MAX_UPLOAD_MB", "15")) * 1024 * 1024
FFMPEG = os.getenv("FFMPEG_BIN", "ffmpeg")
FONT_PATH = os.getenv("FONT_PATH") or None
ALLOWED = {"image/jpeg", "image/png", "image/webp"}

app = FastAPI(title="Persian Ad Agent", version="0.2.0")
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
def index():
    return (APP_DIR / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/health")
def health():
    return {"status": "ok", "app": "Persian Ad Agent", "mode": "local-and-ai"}


@app.post("/api/generate")
async def generate(
    image: UploadFile = File(...),
    description: str = Form(..., min_length=3, max_length=1200),
    headline: str = Form(""),
    cta: str = Form("برای سفارش و اطلاعات بیشتر"),
    duration: int = Form(8, ge=4, le=20),
    aspect: str = Form("9:16"),
    text_provider: str = Form("local"),
    video_provider: str = Form("local"),
):
    if aspect not in {"9:16", "16:9"}:
        raise HTTPException(400, "نسبت تصویر نامعتبر است.")
    if text_provider not in {"local", "openai", "groq", "openrouter", "gemini", "freellmapi"}:
        raise HTTPException(400, "ارائه‌دهنده متن نامعتبر است.")
    if video_provider not in {"local", "replicate", "freellmapi"}:
        raise HTTPException(400, "ارائه‌دهنده ویدیو نامعتبر است.")
    if image.content_type not in ALLOWED:
        raise HTTPException(415, "فرمت عکس باید JPG، PNG یا WEBP باشد.")
    raw = await image.read(MAX_UPLOAD + 1)
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(413, f"حداکثر اندازه عکس {MAX_UPLOAD // (1024*1024)} مگابایت است.")
    job_id = uuid.uuid4().hex
    jobdir = DATA_DIR / job_id
    jobdir.mkdir(parents=True, exist_ok=False)
    source = jobdir / "source"
    source.write_bytes(raw)
    try:
        with Image.open(source) as im:
            im.verify()
        with Image.open(source) as im:
            fmt = (im.format or "").upper()
        ext = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}.get(fmt)
        if not ext:
            raise HTTPException(415, "فرمت عکس پشتیبانی نمی‌شود.")
        image_path = jobdir / ("product" + ext)
        source.rename(image_path)

        if text_provider == "local":
            copy = make_copy(description, headline or None, cta)
            video_prompt = (
                "Create a premium product commercial based on the supplied product image. "
                "Preserve the exact product, packaging, logo and colors. " + description
            )
        elif text_provider == "freellmapi":
            copy = await make_freeapi_copy(description, headline or None, cta, str(image_path))
            video_prompt = copy["video_prompt"]
        else:
            copy = await make_ai_copy(text_provider, description, headline or None, cta)
            video_prompt = copy["video_prompt"]

        subtitles = jobdir / "subtitles.srt"
        if video_provider == "freellmapi":
            output = jobdir / "advertisement.mp4"
            video_bytes = await create_freeapi_video(str(image_path), video_prompt, duration, aspect)
            if not video_bytes:
                raise RuntimeError("FreeLLMAPI ویدیوی خالی برگرداند.")
            output.write_bytes(video_bytes)
            end_seconds = min(duration, 9)
            subtitles.write_text("1\\n00:00:00,000 --> 00:00:0" + str(end_seconds) + ",000\\n" + copy["headline"] + "\\n\\n2\\n00:00:00,000 --> 00:00:0" + str(end_seconds) + ",000\\n" + copy["caption"] + "\\n", encoding="utf-8")
            return {"job_id": job_id, "message": "ویدیو با FreeLLMAPI آماده شد.", "video_url": f"/api/jobs/{job_id}/video", "subtitle_url": f"/api/jobs/{job_id}/subtitles", "headline": copy["headline"], "caption": copy["caption"], "mode": "freellmapi-image-to-video"}
        if video_provider == "replicate":
            prediction = await create_replicate_video(str(image_path), video_prompt, duration, aspect)
            metadata = {
                "provider": "replicate",
                "prediction_id": prediction.get("id"),
                "status": prediction.get("status", "starting"),
                "headline": copy["headline"],
                "caption": copy["caption"],
                "video_prompt": video_prompt,
            }
            (jobdir / "job.json").write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
            return {
                "job_id": job_id, "message": "درخواست ساخت ویدیوی AI ثبت شد.",
                "status_url": f"/api/jobs/{job_id}/status",
                "headline": copy["headline"], "caption": copy["caption"],
                "mode": "replicate-image-to-video",
            }

        output = jobdir / "advertisement.mp4"
        render_video(image_path, output, subtitles, copy["headline"], copy["caption"],
                     duration=duration, aspect=aspect, ffmpeg_bin=FFMPEG, font_path=FONT_PATH)
        return {
            "job_id": job_id, "message": "ویدیو آماده شد.",
            "video_url": f"/api/jobs/{job_id}/video",
            "subtitle_url": f"/api/jobs/{job_id}/subtitles",
            "headline": copy["headline"], "caption": copy["caption"],
            "mode": "local-ken-burns",
        }
    except HTTPException:
        shutil.rmtree(jobdir, ignore_errors=True)
        raise
    except (UnidentifiedImageError, OSError) as exc:
        shutil.rmtree(jobdir, ignore_errors=True)
        raise HTTPException(400, f"فایل عکس معتبر نیست یا قابل خواندن نیست: {exc}")
    except Exception as exc:
        shutil.rmtree(jobdir, ignore_errors=True)
        raise HTTPException(502, f"ساخت محتوا ناموفق بود: {exc}")


def _job_file(job_id: str, filename: str) -> Path:
    if not job_id.isalnum() or len(job_id) != 32:
        raise HTTPException(400, "شناسه کار نامعتبر است.")
    path = DATA_DIR / job_id / filename
    if not path.is_file():
        raise HTTPException(404, "فایل پیدا نشد. شاید کار پاک شده باشد.")
    return path


@app.get("/api/jobs/{job_id}/status")
async def get_job_status(job_id: str):
    metadata_path = _job_file(job_id, "job.json")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    try:
        prediction = await get_replicate_prediction(metadata["prediction_id"])
    except Exception as exc:
        raise HTTPException(502, f"دریافت وضعیت ویدیو ناموفق بود: {exc}")
    metadata["status"] = prediction.get("status", metadata["status"])
    output = prediction.get("output")
    if metadata["status"] == "succeeded" and output:
        metadata["video_url"] = output[0] if isinstance(output, list) else output
    if metadata["status"] == "failed":
        metadata["error"] = prediction.get("error") or "Video generation failed."
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
    return {
        "status": metadata["status"], "video_url": metadata.get("video_url"),
        "error": metadata.get("error"), "headline": metadata["headline"],
        "caption": metadata["caption"],
    }


@app.get("/api/jobs/{job_id}/video")
def get_video(job_id: str):
    return FileResponse(_job_file(job_id, "advertisement.mp4"), media_type="video/mp4", filename="persian-ad.mp4")


@app.get("/api/jobs/{job_id}/subtitles")
def get_subtitles(job_id: str):
    return FileResponse(_job_file(job_id, "subtitles.srt"), media_type="application/x-subrip; charset=utf-8", filename="subtitles-fa.srt")
