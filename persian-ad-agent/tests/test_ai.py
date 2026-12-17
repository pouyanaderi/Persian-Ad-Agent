import pytest

from app.ai import TEXT_MODELS, _extract_json


def test_extracts_json_from_markdown_fence():
    result = _extract_json("""```json
{\"headline\":\"تیتر\",\"caption\":\"متن\",\"video_prompt\":\"cinematic product shot\"}
```""")
    assert result["headline"] == "تیتر"
    assert result["video_prompt"] == "cinematic product shot"


def test_rejects_non_json_model_output():
    with pytest.raises(ValueError):
        _extract_json("This is not JSON")


def test_supported_openai_compatible_providers():
    assert {"openai", "groq", "openrouter"} <= set(TEXT_MODELS)


def test_freeapi_settings_uses_local_gateway(monkeypatch):
    from app.ai import _freeapi_settings

    monkeypatch.setenv("FREELLMAPI_API_KEY", "freellmapi-test-key")
    monkeypatch.delenv("FREELLMAPI_BASE_URL", raising=False)
    monkeypatch.delenv("FREELLMAPI_TEXT_MODEL", raising=False)
    monkeypatch.delenv("FREELLMAPI_VIDEO_MODEL", raising=False)

    assert _freeapi_settings() == (
        "http://localhost:3001/v1",
        "freellmapi-test-key",
        "auto:smart",
        "auto",
    )


def test_freeapi_settings_requires_unified_key(monkeypatch):
    from app.ai import _freeapi_settings

    monkeypatch.delenv("FREELLMAPI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="FREELLMAPI_API_KEY"):
        _freeapi_settings()
