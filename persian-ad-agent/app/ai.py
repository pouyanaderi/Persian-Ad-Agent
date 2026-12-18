"""Pluggable AI adapters for Persian ad copy and image-to-video generation."""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

import httpx

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


TEXT_MODELS = {
    "openai": ("OPENAI_API_KEY", "OPENAI_MODEL", "https://api.openai.com/v1", "gpt-4o-mini"),
    "groq": ("GROQ_API_KEY", "GROQ_MODEL", "https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "openrouter": ("OPENROUTER_API_KEY", "OPENROUTER_MODEL", "https://openrouter.ai/api/v1", "openai/gpt-4o-mini"),
}


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.I).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("مدل خروجی JSON معتبر برنگرداند.")
    value = json.loads(text[start:end + 1])
    if not isinstance(value, dict):
        raise ValueError("ساختار خروجی مدل نامعتبر است.")
    return value


async def make_ai_copy(
    provider: str, description: str, headline: str | None, cta: str
) -> dict[str, str]:
    """Generate Persian ad copy and a visual prompt using the selected LLM."""
    system = (
        "You are a Persian-language advertising creative director. "
        "Return ONLY valid JSON with string keys headline, caption, video_prompt. "
        "Write headline and caption naturally in Persian. Keep claims grounded in the user's "
        "description; never invent certifications, prices, guarantees or product features. "
        "video_prompt must be a detailed English image-to-video prompt that preserves the "
        "uploaded product's exact identity, shape, logo, colors and packaging; animate only "
        "camera, lighting, background and tasteful surrounding elements."
    )
    user = (
        f"Product and campaign brief: {description}\n"
        f"Preferred headline: {headline or 'Create a strong short Persian headline'}\n"
        f"Call to action: {cta}\n"
        "Create a concise social-media ad. Return JSON only."
    )
    timeout = httpx.Timeout(90.0, connect=15.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        if provider == "gemini":
            key = os.getenv("GEMINI_API_KEY")
            model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
            if not key:
                raise RuntimeError("GEMINI_API_KEY تنظیم نشده است.")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            response = await client.post(
                url, params={"key": key},
                json={"systemInstruction": {"parts": [{"text": system}]},
                      "contents": [{"parts": [{"text": user}]}],
                      "generationConfig": {"responseMimeType": "application/json"}},
            )
            response.raise_for_status()
            body = response.json()
            content = body["candidates"][0]["content"]["parts"][0]["text"]
        elif provider in TEXT_MODELS:
            key_env, model_env, base_url, default_model = TEXT_MODELS[provider]
            key = os.getenv(key_env)
            if not key:
                raise RuntimeError(f"{key_env} تنظیم نشده است.")
            model = os.getenv(model_env, default_model)
            response = await client.post(
                base_url + "/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": model, "temperature": 0.7,
                      "messages": [{"role": "system", "content": system},
                                   {"role": "user", "content": user}]},
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        else:
            raise ValueError("ارائه‌دهنده هوش مصنوعی متنی پشتیبانی نمی‌شود.")

    result = _extract_json(content)
    return {
        "headline": str(result.get("headline") or headline or description[:48])[:64],
        "caption": str(result.get("caption") or f"{description}\n{cta}")[:1200],
        "video_prompt": str(result.get("video_prompt") or description)[:3000],
    }


async def create_replicate_video(image_path: str, prompt: str, duration: int, aspect: str) -> dict[str, Any]:
    """Submit an image-to-video prediction to a configurable Replicate model."""
    token = os.getenv("REPLICATE_API_TOKEN")
    model = os.getenv("REPLICATE_VIDEO_MODEL", "minimax/video-01")
    image_field = os.getenv("REPLICATE_VIDEO_IMAGE_FIELD", "first_frame_image")
    duration_field = os.getenv("REPLICATE_VIDEO_DURATION_FIELD", "")
    aspect_field = os.getenv("REPLICATE_VIDEO_ASPECT_FIELD", "")
    if not token:
        raise RuntimeError("REPLICATE_API_TOKEN تنظیم نشده است.")
    import base64
    from pathlib import Path

    path = Path(image_path)
    mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".png": "image/png", ".webp": "image/webp"}.get(path.suffix.lower(), "application/octet-stream")
    data_uri = f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    inputs: dict[str, Any] = {
        "prompt": prompt,
        image_field: data_uri,

    }
    if duration_field:
        inputs[duration_field] = duration
    if aspect_field:
        inputs[aspect_field] = aspect
    url = f"https://api.replicate.com/v1/models/{model}/predictions"
    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=20.0)) as client:
        response = await client.post(
            url, headers={"Authorization": f"Bearer {token}", "Prefer": "wait=5"},
            json={"input": inputs},
        )
        response.raise_for_status()
        return response.json()


async def get_replicate_prediction(prediction_id: str) -> dict[str, Any]:
    token = os.getenv("REPLICATE_API_TOKEN")
    if not token:
        raise RuntimeError("REPLICATE_API_TOKEN تنظیم نشده است.")
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            f"https://api.replicate.com/v1/predictions/{prediction_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        response.raise_for_status()
        return response.json()

def _freeapi_settings() -> tuple[str, str, str, str]:
    base_url = os.getenv('FREELLMAPI_BASE_URL', 'http://127.0.0.1:31415/v1').rstrip('/')
    api_key = os.getenv('FREELLMAPI_API_KEY', '')
    text_model = os.getenv('FREELLMAPI_TEXT_MODEL', 'auto:smart')
    video_model = os.getenv('FREELLMAPI_VIDEO_MODEL', 'auto')
    if not api_key:
        raise RuntimeError('FREELLMAPI_API_KEY تنظیم نشده است. کلید یکپارچه را از داشبورد FreeLLMAPI وارد کن.')
    return base_url, api_key, text_model, video_model


def _freeapi_model_state_path():
    from pathlib import Path
    return Path(os.getenv("FREELLMAPI_MODEL_STATE_FILE", "./data/freellmapi-model.json"))


def _load_saved_freeapi_model() -> str | None:
    try:
        state = json.loads(_freeapi_model_state_path().read_text(encoding="utf-8"))
        model = state.get("model")
        return model if isinstance(model, str) and model else None
    except (OSError, ValueError, AttributeError):
        return None


def _save_selected_freeapi_model(model: str) -> None:
    path = _freeapi_model_state_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"model": model}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        logger.exception("Could not persist selected FreeLLMAPI model")


def _freeapi_model_candidates(base_url: str, api_key: str, preferred: str) -> list[str]:
    """Build a bounded candidate list, prioritizing the saved/configured model and vision models."""
    configured = [
        item.strip()
        for item in os.getenv("FREELLMAPI_MODEL_CANDIDATES", "").split(",")
        if item.strip()
    ]
    saved = _load_saved_freeapi_model()
    candidates: list[str] = []
    for model in [saved, preferred, *configured]:
        if model and model.lower() not in {"auto", "auto:smart", "auto-route"} and model not in candidates:
            candidates.append(model)

    try:
        response = httpx.get(
            base_url + "/models",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=15.0,
        )
        response.raise_for_status()
        available = response.json().get("data", [])
        model_ids = [
            item.get("id") for item in available
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        ]
        # Prefer models whose identifiers suggest image/multimodal support.
        vision_hints = ("vision", "-vl", "vl-", "omni", "gemini", "gpt-4o", "gpt-4.1")
        vision_models = [
            model for model in model_ids
            if any(hint in model.lower() for hint in vision_hints)
        ]
        for model in vision_models + model_ids:
            if model not in candidates:
                candidates.append(model)
    except Exception as exc:
        logger.warning("Could not list FreeLLMAPI models: %s", exc)

    limit = max(1, min(int(os.getenv("FREELLMAPI_MAX_MODEL_ATTEMPTS", "8")), 20))
    return candidates[:limit]


async def make_freeapi_copy(description: str, headline: str | None, cta: str, image_path: str) -> dict[str, str]:
    """Generate copy with the first healthy FreeLLMAPI model that accepts image input and returns JSON."""
    import base64
    from pathlib import Path

    base_url, api_key, preferred_model, _ = _freeapi_settings()
    path = Path(image_path)
    mime = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp'}.get(path.suffix.lower(), 'application/octet-stream')
    encoded = base64.b64encode(path.read_bytes()).decode('ascii')
    system = (
        'You are a Persian advertising creative director. Analyze the attached product photo and brief. '
        'Return ONLY valid JSON with string keys headline, caption, video_prompt. Write headline and caption in Persian. '
        'Never invent features, prices, certifications or guarantees. video_prompt must be detailed English image-to-video direction. '
        'Preserve the exact product identity, packaging, logo, label, shape and colors; animate camera, lighting and background only.'
    )
    user = (
        f'Campaign brief: {description}\n'
        f'Preferred headline: {headline or "Create a short strong Persian headline"}\n'
        f'Call to action: {cta}\nReturn JSON only.'
    )
    image_part = {
        'type': 'image_url',
        'image_url': {'url': f'data:{mime};base64,{encoded}'},
    }
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
    }
    candidates = _freeapi_model_candidates(base_url, api_key, preferred_model)
    if not candidates:
        raise RuntimeError("FreeLLMAPI هیچ مدل قابل آزمایشی برنگرداند.")

    failures: list[str] = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=15.0)) as client:
        for index, model in enumerate(candidates, start=1):
            logger.info("Testing FreeLLMAPI model %s (%s/%s)", model, index, len(candidates))
            payload = {
                'model': model,
                'temperature': 0.6,
                'messages': [
                    {'role': 'system', 'content': system},
                    {'role': 'user', 'content': [
                        {'type': 'text', 'text': user},
                        image_part,
                    ]},
                ],
            }
            try:
                response = await client.post(
                    base_url + '/chat/completions',
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                content = response.json()['choices'][0]['message']['content']
                if isinstance(content, list):
                    content = '\n'.join(
                        part.get('text', '') for part in content
                        if isinstance(part, dict) and part.get('type') == 'text'
                    )
                result = _extract_json(content)
                _save_selected_freeapi_model(model)
                os.environ["FREELLMAPI_TEXT_MODEL"] = model
                logger.info("Selected working FreeLLMAPI model: %s", model)
                return {
                    'headline': str(result.get('headline') or headline or description[:48])[:64],
                    'caption': str(result.get('caption') or f'{description}\n{cta}')[:1200],
                    'video_prompt': str(result.get('video_prompt') or description)[:3000],
                }
            except Exception as exc:
                status = getattr(getattr(exc, "response", None), "status_code", None)
                detail = str(exc)
                if status:
                    try:
                        detail += " | " + exc.response.text[:240]
                    except Exception:
                        pass
                failures.append(f"{model}: {detail}")
                logger.warning("FreeLLMAPI model %s failed (HTTP %s): %s", model, status or "n/a", detail)

    summary = " | ".join(failures[-8:])
    raise RuntimeError(
        f"هیچ‌کدام از مدل‌های FreeLLMAPI در آزمون متن+تصویر موفق نشدند. "
        f"تعداد مدل‌های بررسی‌شده: {len(candidates)}. جزئیات: {summary}"
    )

async def create_freeapi_video(image_path: str, prompt: str, duration: int, aspect: str) -> bytes:
    import base64
    from pathlib import Path
    base_url, api_key, _, video_model = _freeapi_settings()
    path = Path(image_path)
    mime = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp'}.get(path.suffix.lower(), 'application/octet-stream')
    encoded = base64.b64encode(path.read_bytes()).decode('ascii')
    payload = {'model': video_model, 'prompt': prompt, 'image': f'data:{mime};base64,{encoded}', 'duration': duration, 'aspect_ratio': aspect}
    async with httpx.AsyncClient(timeout=httpx.Timeout(310.0, connect=20.0)) as client:
        response = await client.post(base_url + '/videos/generations', headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'}, json=payload)
        response.raise_for_status()
        content = response.content
        if len(content) < 12 or content[4:8] != b'ftyp':
            raise RuntimeError('FreeLLMAPI پاسخ MP4 معتبر برنگرداند: ' + response.text[:300])
        return content
