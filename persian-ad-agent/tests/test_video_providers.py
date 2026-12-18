from app.video_providers import available_video_providers, free_video_provider_ready


def test_free_video_provider_requires_explicit_free_confirmation(monkeypatch):
    monkeypatch.setenv("FREELLMAPI_API_KEY", "test-key")
    monkeypatch.setenv("FREELLMAPI_VIDEO_ENABLED", "true")
    monkeypatch.delenv("FREELLMAPI_VIDEO_FREE_ONLY", raising=False)
    assert free_video_provider_ready() is False


def test_free_video_provider_is_ready_only_when_all_gates_are_true(monkeypatch):
    monkeypatch.setenv("FREELLMAPI_API_KEY", "test-key")
    monkeypatch.setenv("FREELLMAPI_VIDEO_ENABLED", "true")
    monkeypatch.setenv("FREELLMAPI_VIDEO_FREE_ONLY", "true")
    assert free_video_provider_ready() is True


def test_replicate_is_not_available_by_default(monkeypatch):
    monkeypatch.setenv("REPLICATE_API_TOKEN", "test-token")
    monkeypatch.delenv("REPLICATE_VIDEO_ALLOW_PAID", raising=False)
    providers = {item["id"]: item for item in available_video_providers()}
    assert providers["replicate"]["available"] is False
    assert providers["replicate"]["paid"] is True
