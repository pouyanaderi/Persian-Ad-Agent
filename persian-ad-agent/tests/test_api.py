from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


def _png_bytes():
    buffer = BytesIO()
    Image.new("RGB", (80, 80), "blue").save(buffer, format="PNG")
    return buffer.getvalue()


def test_health_endpoint():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_generate_local_video_uses_renderer(monkeypatch, tmp_path):
    import app.main as main

    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    def fake_render(image_path, output, subtitle_path, headline, caption, **kwargs):
        output = __import__("pathlib").Path(output)
        output.write_bytes(b"fake-mp4")
        __import__("pathlib").Path(subtitle_path).write_text("fake-srt", encoding="utf-8")
    monkeypatch.setattr(main, "render_video", fake_render)

    response = TestClient(app).post(
        "/api/generate",
        data={"description": "محصول آزمایشی", "text_provider": "local",
              "video_provider": "local", "duration": "8", "aspect": "9:16"},
        files={"image": ("product.png", _png_bytes(), "image/png")},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mode"] == "local-ken-burns"
    assert TestClient(app).get(payload["video_url"]).content == b"fake-mp4"


def test_generate_rejects_unsupported_aspect():
    response = TestClient(app).post(
        "/api/generate",
        data={"description": "محصول آزمایشی", "aspect": "1:1"},
        files={"image": ("product.png", _png_bytes(), "image/png")},
    )
    assert response.status_code == 400



def test_auto_video_provider_fails_closed_without_verified_free_provider(monkeypatch, tmp_path):
    import app.main as main

    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    monkeypatch.delenv("FREELLMAPI_VIDEO_ENABLED", raising=False)
    monkeypatch.delenv("FREELLMAPI_VIDEO_FREE_ONLY", raising=False)
    monkeypatch.delenv("REPLICATE_VIDEO_ALLOW_PAID", raising=False)

    response = TestClient(app).post(
        "/api/generate",
        data={"description": "محصول آزمایشی", "text_provider": "local",
              "video_provider": "auto", "duration": "8", "aspect": "9:16"},
        files={"image": ("product.png", _png_bytes(), "image/png")},
    )
    assert response.status_code == 503
    assert "No paid provider was called" in response.json()["detail"]


def test_replicate_requires_explicit_paid_opt_in(monkeypatch, tmp_path):
    import app.main as main

    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    monkeypatch.setenv("REPLICATE_API_TOKEN", "test-token")
    monkeypatch.delenv("REPLICATE_VIDEO_ALLOW_PAID", raising=False)

    response = TestClient(app).post(
        "/api/generate",
        data={"description": "محصول آزمایشی", "text_provider": "local",
              "video_provider": "replicate", "duration": "8", "aspect": "9:16"},
        files={"image": ("product.png", _png_bytes(), "image/png")},
    )
    assert response.status_code == 403
    assert "explicitly enable" in response.json()["detail"]
