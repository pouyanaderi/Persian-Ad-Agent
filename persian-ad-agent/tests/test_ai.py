import pytest

from app.ai import TEXT_MODELS, _extract_json


def test_extracts_json_from_markdown_fence():
    result = _extract_json('\\`\\`\\`json\\n{"headline":"تیتر","caption":"متن","video_prompt":"cinematic product shot"}\\n\\`\\`\\`')
    assert result["headline"] == "تیتر"
    assert result["video_prompt"] == "cinematic product shot"


def test_rejects_non_json_model_output():
    with pytest.raises(ValueError):
        _extract_json("This is not JSON")


def test_supported_openai_compatible_providers():
    assert {"openai", "groq", "openrouter"} <= set(TEXT_MODELS)
