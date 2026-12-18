"""Deterministic Persian ad copy fallback."""
from __future__ import annotations

def make_copy(description: str, headline: str | None = None, cta: str = "برای سفارش و اطلاعات بیشتر") -> dict[str, str]:
    clean = " ".join(description.split())
    title = (headline or clean[:48] or "معرفی محصول").strip()[:64]
    caption = f"{clean}\n{cta}".strip()[:1200]
    prompt = (
        "Create a polished product commercial from the supplied image. "
        "Preserve the exact product identity, shape, logo, label, packaging and colors. "
        "Use subtle camera movement, premium lighting and a clean background. "
        f"Campaign brief: {clean}"
    )
    return {"headline": title, "caption": caption, "video_prompt": prompt}
