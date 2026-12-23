"""Deterministic Persian ad copy fallback."""
from __future__ import annotations


def make_copy(
    description: str,
    headline: str | None = None,
    cta: str = "برای سفارش و اطلاعات بیشتر",
    audio_mode: str = "auto",
    duration: int = 8,
    aspect: str = "9:16",
) -> dict[str, str]:
    clean = " ".join(description.split())
    title = (headline or clean[:48] or "معرفی محصول").strip()[:64]
    caption = f"{clean}\n{cta}".strip()[:1200]
    prompt = (
        "Create a polished product commercial from the supplied image. "
        "Preserve the exact product identity, shape, logo, label, packaging and colors. "
        "Use subtle camera movement, premium lighting and a clean background. "
        f"Campaign brief: {clean}"
    )
    voiceover = "" if audio_mode == "no_voice" else f"{title}. {clean}. {cta}"
    dialogue = (
        f"— سلام، این محصول چه ویژگی‌ای دارد؟\n— {clean}\n"
        f"— برای تهیه‌اش چه‌کار کنم؟\n— {cta}"
        if audio_mode == "dialogue" else ""
    )
    first = max(1, duration // 3)
    second = max(2, 2 * duration // 3)
    shot_list = (
        f"0-{first}s: Premium opening shot, introduce the product clearly. "
        f"{first}-{second}s: Slow camera move and attractive detail shots. "
        f"{second}-{duration}s: Clean hero frame and final call to action. "
        f"Format {aspect}; use supplied product image as visual reference."
    )
    return {
        "headline": title,
        "caption": caption,
        "video_prompt": prompt,
        "voiceover": voiceover,
        "dialogue": dialogue,
        "shot_list": shot_list,
        "negative_prompt": (
            "Do not alter product identity, logo, label, package, shape or colors. "
            "No invented claims, garbled text, watermark, extra products or distorted hands."
        ),
    }
