from pathlib import Path

import pytest
from PIL import Image

from app.video import SIZE, _fit_image, _make_srt


def test_supported_aspect_sizes():
    assert SIZE["9:16"] == (720, 1280)
    assert SIZE["16:9"] == (1280, 720)


def test_fit_image_returns_exact_dimensions():
    image = Image.new("RGB", (400, 200), "white")
    assert _fit_image(image, (720, 1280)).size == (720, 1280)


def test_srt_is_written_as_utf8(tmp_path: Path):
    target = tmp_path / "subtitles.srt"
    _make_srt(target, "تیتر", "متن فارسی", 8)
    content = target.read_text(encoding="utf-8")
    assert "تیتر" in content and "متن فارسی" in content
