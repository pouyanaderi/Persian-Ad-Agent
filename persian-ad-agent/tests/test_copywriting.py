from app.copywriting import make_copy


def test_local_copy_contains_description_and_cta():
    result = make_copy("یک ماگ سرامیکی زیبا", cta="خرید کنید")
    assert "ماگ" in result["caption"]
    assert result["headline"]
    assert "خرید کنید" in result["caption"]
    assert result["video_prompt"]


def test_headline_is_limited():
    assert len(make_copy("محصول", "الف" * 100)["headline"]) <= 64
