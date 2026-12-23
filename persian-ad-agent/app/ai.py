"""AI text and image-to-video provider adapters."""
from __future__ import annotations

import base64
import json
import logging
import os
import re
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger("persian_ad_agent.ai")

PROVIDERS = {
    "freeai": ("FREEAI_API_KEY", "FREEAI_MODEL", "FREEAI_BASE_URL", "https://www.freeai.com/api/v1", "auto/chat:free"),
    "openai": ("OPENAI_API_KEY", "OPENAI_MODEL", "OPENAI_BASE_URL", "https://api.openai.com/v1", "gpt-4o-mini"),
    "groq": ("GROQ_API_KEY", "GROQ_MODEL", "GROQ_BASE_URL", "https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "openrouter": ("OPENROUTER_API_KEY", "OPENROUTER_MODEL", "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1", "openai/gpt-4o-mini"),
}


def extract_json(raw: str) -> dict[str, Any]:
    value = re.sub(r"^\s*[\x60]{3}(?:json)?\s*|\s*[\x60]{3}\s*$", "", raw.strip(), flags=re.I).strip()
    start, end = value.find("{"), value.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("AI response did not contain a JSON object")
    parsed = json.loads(value[start:end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("AI response JSON must be an object")
    return parsed


def _normalize_copy(data: dict[str, Any], description: str, headline: str | None, cta: str) -> dict[str, str]:
    title = str(data.get("headline") or headline or description[:48]).strip()[:64]
    caption = str(data.get("caption") or f"{description}\n{cta}").strip()[:1200]
    prompt = str(data.get("video_prompt") or description).strip()[:3000]
    if not title or not caption or not prompt:
        raise ValueError("AI response is missing required advertising fields")
    voiceover = str(data.get("voiceover") or "").strip()[:1600]
    dialogue = str(data.get("dialogue") or "").strip()[:1600]
    shot_list = str(data.get("shot_list") or "").strip()[:4000]
    negative_prompt = str(data.get("negative_prompt") or "").strip()[:1200]
    return {
        "headline": title,
        "caption": caption,
        "video_prompt": prompt,
        "voiceover": voiceover,
        "dialogue": dialogue,
        "shot_list": shot_list,
        "negative_prompt": negative_prompt,
    }


def _state_file() -> Path:
    return Path(os.getenv("FREELLMAPI_MODEL_STATE_FILE", "./data/freellmapi-model.json"))


def _load_model() -> str | None:
    try:
        value = json.loads(_state_file().read_text(encoding="utf-8")).get("model")
        return value if isinstance(value, str) and value else None
    except (OSError, ValueError, AttributeError):
        return None


def _save_model(model: str) -> None:
    path = _state_file()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"model": model}, indent=2), encoding="utf-8")
    except OSError:
        logger.warning("Could not save selected FreeLLMAPI model", exc_info=True)


async def _freeapi_candidates(client: httpx.AsyncClient, base: str, key: str, preferred: str) -> list[str]:
    candidates: list[str] = []
    for item in [_load_model(), preferred, *os.getenv("FREELLMAPI_MODEL_CANDIDATES", "").split(",")]:
        item = (item or "").strip()
        if item and item.lower() not in {"auto", "auto:smart", "auto-route"} and item not in candidates:
            candidates.append(item)
    try:
        response = await client.get(base + "/models", headers={"Authorization": f"Bearer {key}"})
        response.raise_for_status()
        models = response.json().get("data", [])
        ids = [m.get("id") for m in models if isinstance(m, dict) and isinstance(m.get("id"), str)]
        vision = [m for m in ids if any(k in m.lower() for k in ("vision", "-vl", "vl-", "omni", "gemini", "gpt-4o", "gpt-4.1"))]
        for model in vision + ids:
            if model not in candidates:
                candidates.append(model)
    except Exception as exc:
        logger.warning("FreeLLMAPI model discovery failed: %s", exc)
    limit = max(1, min(int(os.getenv("FREELLMAPI_MAX_MODEL_ATTEMPTS", "6")), 12))
    return candidates[:limit]


async def _chat(client: httpx.AsyncClient, base: str, key: str, model: str,
                description: str, headline: str | None, cta: str, image_path: str | None,
                audio_mode: str = "auto", duration: int = 8, aspect: str = "9:16") -> dict[str, str]:
    system = (
        "You are a senior Persian advertising copywriter and creative director. "
        "Return only a JSON object with string keys headline, caption, video_prompt, voiceover, dialogue, shot_list, negative_prompt. "
        "Write headline, caption, voiceover and dialogue in natural Persian. Never invent product features, prices, "
        "certifications, guarantees or claims. video_prompt, shot_list and negative_prompt must be in English. "
        "Create a practical 3-5 shot ad plan with timestamps matching the requested duration, camera movement, "
        "lighting, transitions and sound cues. video_prompt must preserve the exact product, logo, packaging, shape and colors. "
        "If audio mode is no_voice, set voiceover and dialogue to empty strings and specify music/sound design only. "
        "If audio mode is dialogue, write a short natural exchange; if voiceover, write spoken narration; if auto, choose the best fit. "
        "Keep spoken words short enough to fit the duration. Never ask the video model to render Persian text; put exact on-screen copy separately in the shot list."
    )
    user_text = (
        f"Product brief: {description}\nPreferred headline: {headline or 'Create a concise Persian headline'}\n"
        f"Call to action: {cta}\nAudio mode: {audio_mode}\nVideo duration: {duration} seconds\nAspect ratio: {aspect}\nReturn JSON only."
    )
    content: Any = user_text
    if image_path:
        path = Path(image_path)
        mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}.get(path.suffix.lower())
        if not mime:
            raise ValueError("Unsupported image type for vision model")
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        content = [{"type": "text", "text": user_text},
                   {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{encoded}"}}]
    response = await client.post(
        base + "/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={"model": model, "temperature": 0.6,
              "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]},
    )
    if response.is_error:
        raise RuntimeError(
            f"Chat completion failed (HTTP {response.status_code}): {response.text[:1200]}"
        )
    raw = response.json()["choices"][0]["message"]["content"]
    if isinstance(raw, list):
        raw = "".join(part.get("text", "") for part in raw if isinstance(part, dict))
    return _normalize_copy(extract_json(str(raw)), description, headline, cta)


async def make_ai_copy(provider: str, description: str, headline: str | None, cta: str,
                       image_path: str | None = None, audio_mode: str = "auto",
                       duration: int = 8, aspect: str = "9:16") -> dict[str, str]:
    timeout = httpx.Timeout(90.0, connect=15.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        if provider == "freellmapi":
            base = os.getenv("FREELLMAPI_BASE_URL", "http://127.0.0.1:31415/v1").rstrip("/")
            key = os.getenv("FREELLMAPI_API_KEY", "")
            preferred = os.getenv("FREELLMAPI_TEXT_MODEL", "auto")
            if not key:
                raise RuntimeError("FREELLMAPI_API_KEY is not configured")
            candidates = await _freeapi_candidates(client, base, key, preferred)
            if not candidates:
                raise RuntimeError("No FreeLLMAPI model candidates found. Check the gateway /v1/models endpoint.")
            failures = []
            for model in candidates:
                try:
                    logger.info("Testing FreeLLMAPI model: %s", model)
                    result = await _chat(client, base, key, model, description, headline, cta, image_path, audio_mode, duration, aspect)
                    _save_model(model)
                    logger.info("Selected working FreeLLMAPI model: %s", model)
                    return result
                except Exception as exc:
                    detail = str(exc)
                    if isinstance(exc, httpx.HTTPStatusError):
                        detail = f"HTTP {exc.response.status_code}: {exc.response.text[:300]}"
                    logger.warning("FreeLLMAPI model %s failed: %s", model, detail)
                    failures.append(f"{model}: {detail}")
            raise RuntimeError("All FreeLLMAPI model attempts failed: " + " | ".join(failures[-6:]))

        if provider not in PROVIDERS:
            raise ValueError(f"Unsupported text provider: {provider}")
        key_env, model_env, base_env, default_base, default_model = PROVIDERS[provider]
        key = os.getenv(key_env, "")
        if not key:
            raise RuntimeError(f"{key_env} is not configured")
        base = os.getenv(base_env, default_base).rstrip("/")
        model = os.getenv(model_env, default_model)
        return await _chat(client, base, key, model, description, headline, cta, image_path, audio_mode, duration, aspect)


async def create_replicate_video(image_path: str, prompt: str, duration: int, aspect: str) -> dict[str, Any]:
    token = os.getenv("REPLICATE_API_TOKEN", "")
    model = os.getenv("REPLICATE_VIDEO_MODEL", "minimax/video-01")
    image_field = os.getenv("REPLICATE_VIDEO_IMAGE_FIELD", "first_frame_image")
    if not token:
        raise RuntimeError("REPLICATE_API_TOKEN is not configured")
    path = Path(image_path)
    mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}.get(path.suffix.lower())
    if not mime:
        raise ValueError("Unsupported image format")
    image_data = f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    inputs: dict[str, Any] = {"prompt": prompt, image_field: image_data}
    if os.getenv("REPLICATE_VIDEO_DURATION_FIELD"):
        inputs[os.environ["REPLICATE_VIDEO_DURATION_FIELD"]] = duration
    if os.getenv("REPLICATE_VIDEO_ASPECT_FIELD"):
        inputs[os.environ["REPLICATE_VIDEO_ASPECT_FIELD"]] = aspect
    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=20.0)) as client:
        response = await client.post(
            f"https://api.replicate.com/v1/models/{model}/predictions",
            headers={"Authorization": f"Bearer {token}", "Prefer": "wait=5"},
            json={"input": inputs},
        )
        response.raise_for_status()
        return response.json()


async def get_replicate_prediction(prediction_id: str) -> dict[str, Any]:
    token = os.getenv("REPLICATE_API_TOKEN", "")
    if not token:
        raise RuntimeError("REPLICATE_API_TOKEN is not configured")
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            f"https://api.replicate.com/v1/predictions/{prediction_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        response.raise_for_status()
        return response.json()
