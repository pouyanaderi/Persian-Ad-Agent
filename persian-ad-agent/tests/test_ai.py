import pytest

from app.ai import extract_json, _normalize_copy


def test_extract_json_from_markdown_fence():
    result = extract_json('''```json
{"headline":"تیتر","caption":"متن","video_prompt":"cinematic product shot"}
```''')
    assert result["headline"] == "تیتر"


def test_extract_json_rejects_plain_text():
    with pytest.raises(ValueError):
        extract_json("not json")


def test_normalize_copy_uses_fallbacks():
    result = _normalize_copy({}, "محصول", None, "سفارش")
    assert result["headline"] == "محصول"
    assert "سفارش" in result["caption"]
