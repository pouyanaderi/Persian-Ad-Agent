"""Local still-image-to-MP4 renderer powered by Pillow and FFmpeg."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features

SIZE = {"9:16": (720, 1280), "16:9": (1280, 720)}
FPS = 24


def _font_path(configured: str | None = None) -> str:
    candidates = [
        configured,
        "C:/Windows/Fonts/tahoma.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/vazirmatn/Vazirmatn-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(candidate)
    raise RuntimeError("No Unicode font found. Set FONT_PATH to a .ttf font (Vazirmatn or Tahoma recommended).")


def _fit_image(source: Image.Image, size: tuple[int, int]) -> Image.Image:
    width, height = size
    ratio = max(width / source.width, height / source.height)
    resized = source.resize((round(source.width * ratio), round(source.height * ratio)), Image.Resampling.LANCZOS)
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def _wrap(text: str, font: ImageFont.FreeTypeFont, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if current and draw.textbbox((0, 0), trial, font=font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return lines or [""]


def _draw_text(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font: ImageFont.FreeTypeFont,
               fill: str, max_width: int, line_spacing: int = 12) -> int:
    y = xy[1]
    direction = "rtl" if features.check("raqm") else None
    for paragraph in text.splitlines() or [""]:
        for line in _wrap(paragraph, font, max_width, draw):
            kwargs = {"font": font, "fill": fill, "anchor": "ra", "stroke_width": 1, "stroke_fill": "#202020"}
            if direction:
                kwargs["direction"] = direction
            draw.text((xy[0] + max_width, y), line, **kwargs)
            box = draw.textbbox((0, 0), line or " ", font=font, direction=direction) if direction else draw.textbbox((0, 0), line or " ", font=font)
            y += max(1, box[3] - box[1]) + line_spacing
    return y


def _make_srt(path: Path, headline: str, caption: str, duration: int) -> None:
    end = f"00:00:{duration:02d},000"
    text = f"1\n00:00:00,000 --> {end}\n{headline}\n\n2\n00:00:00,000 --> {end}\n{caption}\n"
    path.write_text(text, encoding="utf-8")


def render_video(image_path: str | Path, output_path: str | Path, subtitle_path: str | Path,
                 headline: str, caption: str, duration: int = 8, aspect: str = "9:16",
                 ffmpeg_bin: str = "ffmpeg", font_path: str | None = None) -> Path:
    if aspect not in SIZE:
        raise ValueError("aspect must be 9:16 or 16:9")
    if not 4 <= int(duration) <= 20:
        raise ValueError("duration must be between 4 and 20 seconds")
    executable = shutil.which(ffmpeg_bin) if not Path(ffmpeg_bin).is_file() else ffmpeg_bin
    if not executable:
        raise RuntimeError(f"FFmpeg executable not found: {ffmpeg_bin}")

    output = Path(output_path)
    subtitles = Path(subtitle_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    subtitles.parent.mkdir(parents=True, exist_ok=True)
    width, height = SIZE[aspect]
    font_file = _font_path(font_path)

    with Image.open(image_path) as original:
        canvas = _fit_image(original.convert("RGB"), (width, height)).convert("RGBA")

    # A dark translucent lower panel keeps the product visible and text readable.
    panel_height = int(height * (0.36 if aspect == "9:16" else 0.43))
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    panel = Image.new("RGBA", (width, panel_height), (8, 12, 20, 190))
    overlay.alpha_composite(panel, (0, height - panel_height))
    canvas = Image.alpha_composite(canvas, overlay)
    draw = ImageDraw.Draw(canvas)
    title_font = ImageFont.truetype(font_file, size=max(30, int(width * 0.052)))
    body_font = ImageFont.truetype(font_file, size=max(22, int(width * 0.031)))
    margin = int(width * 0.075)
    y = height - panel_height + int(panel_height * 0.16)
    y = _draw_text(draw, (margin, y), headline[:100], title_font, "#FFFFFF", width - 2 * margin, 10)
    y += int(height * 0.018)
    _draw_text(draw, (margin, y), caption[:500], body_font, "#F0F2F5", width - 2 * margin, 8)

    with tempfile.TemporaryDirectory(prefix="persian-ad-") as temp_dir:
        poster = Path(temp_dir) / "poster.png"
        canvas.convert("RGB").save(poster, format="PNG", optimize=True)
        frames = duration * FPS
        zoom = f"zoompan=z='min(zoom+0.00045,1.08)':d=1:s={width}x{height}:fps={FPS},format=yuv420p"
        command = [
            str(executable), "-hide_banner", "-loglevel", "error", "-y",
            "-loop", "1", "-i", str(poster), "-vf", zoom,
            "-frames:v", str(frames), "-an", "-c:v", "libx264",
            "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(output),
        ]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if result.returncode:
            raise RuntimeError(f"FFmpeg failed: {(result.stderr or result.stdout)[-2000:]}")
    _make_srt(subtitles, headline, caption, duration)
    return output
