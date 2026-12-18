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
        "http://127.0.0.1:31415/v1",
        "freellmapi-test-key",
        "auto:smart",
        "auto",
    )


def test_freeapi_settings_requires_unified_key(monkeypatch):
    from app.ai import _freeapi_settings

    monkeypatch.delenv("FREELLMAPI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="FREELLMAPI_API_KEY"):
        _freeapi_settings()


def test_freeapi_model_state_roundtrip(monkeypatch, tmp_path):
    from app.ai import _load_saved_freeapi_model, _save_selected_freeapi_model, _freeapi_model_state_path

    state_path = tmp_path / "model-state.json"
    monkeypatch.setenv("FREELLMAPI_MODEL_STATE_FILE", str(state_path))
    assert _load_saved_freeapi_model() is None
    _save_selected_freeapi_model("vision-model-test")
    assert _load_saved_freeapi_model() == "vision-model-test"


def test_freeapi_model_candidates_prioritize_saved_and_configured(monkeypatch, tmp_path):
    from app.ai import _freeapi_model_candidates, _save_selected_freeapi_model

    monkeypatch.setenv("FREELLMAPI_MODEL_STATE_FILE", str(tmp_path / "model-state.json"))
    monkeypatch.setenv("FREELLMAPI_MODEL_CANDIDATES", "custom-vision,another-model")
    monkeypatch.setenv("FREELLMAPI_MAX_MODEL_ATTEMPTS", "4")
    _save_selected_freeapi_model("previous-working-model")

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"data": [{"id": "qwen3-vl-30b"}, {"id": "plain-text-model"}]}

    monkeypatch.setattr("app.ai.httpx.get", lambda *args, **kwargs: FakeResponse())
    result = _freeapi_model_candidates("http://localhost/v1", "test-key", "gpt-oss-120b")
    assert result == [
        "previous-working-model",
        "gpt-oss-120b",
        "custom-vision",
        "another-model",
    ]


def test_freeapi_settings_defaults_to_desktop_port(monkeypatch):
    from app.ai import _freeapi_settings

    monkeypatch.setenv("FREELLMAPI_API_KEY", "freellmapi-test-key")
    monkeypatch.delenv("FREELLMAPI_BASE_URL", raising=False)
    assert _freeapi_settings()[0] == "http://127.0.0.1:31415/v1"
