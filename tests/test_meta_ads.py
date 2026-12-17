"""Tests for the Meta Ad Library extractor (no network: requests.get is faked)."""
import json

import pytest

from src.config import load_config
from src.extract import meta_ads
from src.extract.meta_ads import MetaApiError, build_params, fetch_ads, save_raw

TOKEN = "SECRET_TOKEN_123"


class FakeResponse:
    """Minimal stand-in for requests.Response."""

    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status

    def json(self):
        return self._payload


def fake_get_factory(responses, calls):
    """Return a fake requests.get that serves responses in order and records calls."""

    def fake_get(url, params=None, timeout=None):
        calls.append(url)
        return responses.pop(0)

    return fake_get


@pytest.fixture
def cfg():
    return load_config()


def test_build_params_spain_all(cfg):
    params = build_params(cfg, search_terms="BYD")
    assert params["ad_reached_countries"] == "['ES']"
    assert params["ad_type"] == "ALL"
    assert params["ad_active_status"] == "ALL"
    assert "age_country_gender_reach_breakdown" in params["fields"]


def test_build_params_page_ids(cfg):
    params = build_params(cfg, page_ids=[1, 2])
    assert params["search_page_ids"] == "[1,2]"


def test_build_params_rejects_11_pages(cfg):
    with pytest.raises(ValueError):
        build_params(cfg, page_ids=list(range(11)))


def test_build_params_requires_a_filter(cfg):
    with pytest.raises(ValueError):
        build_params(cfg)


def test_fetch_follows_paging(cfg, monkeypatch):
    calls = []
    responses = [
        FakeResponse({"data": [{"id": "1"}, {"id": "2"}], "paging": {"next": "https://next-page"}}),
        FakeResponse({"data": [{"id": "3"}]}),
    ]
    monkeypatch.setattr(meta_ads.requests, "get", fake_get_factory(responses, calls))
    ads = fetch_ads(build_params(cfg, search_terms="BYD"), TOKEN, cfg["meta"])
    assert [a["id"] for a in ads] == ["1", "2", "3"]
    assert len(calls) == 2


def test_max_pages_stops_early(cfg, monkeypatch):
    calls = []
    responses = [FakeResponse({"data": [{"id": "1"}], "paging": {"next": "https://next-page"}})]
    monkeypatch.setattr(meta_ads.requests, "get", fake_get_factory(responses, calls))
    ads = fetch_ads(build_params(cfg, search_terms="BYD"), TOKEN, cfg["meta"], max_pages=1)
    assert len(ads) == 1 and len(calls) == 1


def test_identity_error_message(cfg, monkeypatch):
    calls = []
    err = {"error": {"message": "Application does not have permission", "code": 10, "error_subcode": 2332002}}
    responses = [FakeResponse(err, status=400)]
    monkeypatch.setattr(meta_ads.requests, "get", fake_get_factory(responses, calls))
    with pytest.raises(MetaApiError, match="facebook.com/ID") as exc:
        fetch_ads(build_params(cfg, search_terms="BYD"), TOKEN, cfg["meta"])
    assert exc.value.code == 10 and exc.value.subcode == 2332002
    assert len(calls) == 1


def test_rate_limit_retries(cfg, monkeypatch):
    calls = []
    responses = [
        FakeResponse({"error": {"message": "Too many calls", "code": 613}}, status=400),
        FakeResponse({"data": [{"id": "1"}]}),
    ]
    monkeypatch.setattr(meta_ads.requests, "get", fake_get_factory(responses, calls))
    monkeypatch.setattr(meta_ads.time, "sleep", lambda s: None)
    ads = fetch_ads(build_params(cfg, search_terms="BYD"), TOKEN, cfg["meta"])
    assert len(ads) == 1 and len(calls) == 2


def test_rate_limit_gives_up(cfg, monkeypatch):
    calls = []
    limit = {"error": {"message": "Too many calls", "code": 613}}
    responses = [FakeResponse(limit, status=400) for _ in range(10)]
    monkeypatch.setattr(meta_ads.requests, "get", fake_get_factory(responses, calls))
    monkeypatch.setattr(meta_ads.time, "sleep", lambda s: None)
    with pytest.raises(MetaApiError):
        fetch_ads(build_params(cfg, search_terms="BYD"), TOKEN, cfg["meta"])
    assert len(calls) == cfg["meta"]["max_retries"] + 1


def test_token_not_saved(tmp_path):
    ads = [{"id": "1", "ad_snapshot_url": f"https://www.facebook.com/ads/archive/render_ad/?id=1&access_token={TOKEN}"}]
    path = save_raw(ads, tmp_path, "byd")
    text = path.read_text(encoding="utf-8")
    assert TOKEN not in text
    assert json.loads(text)[0]["id"] == "1"


def test_empty_response(cfg, monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(meta_ads.requests, "get", fake_get_factory([FakeResponse({"data": []})], calls))
    ads = fetch_ads(build_params(cfg, search_terms="nothing"), TOKEN, cfg["meta"])
    assert ads == []
    assert json.loads(save_raw(ads, tmp_path, "empty").read_text(encoding="utf-8")) == []


def test_summarize_ads():
    ads = [
        {"id": "1", "ad_delivery_start_time": "2026-03-10", "ad_delivery_stop_time": "2026-04-01"},
        {"id": "2", "ad_delivery_start_time": "2025-12-20"},
        {"id": "3"},
    ]
    assert meta_ads.summarize_ads(ads) == {
        "ads": 3, "active": 2, "first_start": "2025-12-20", "last_start": "2026-03-10",
    }


def test_download_all_one_file_per_brand_and_skips_errors(cfg, monkeypatch, tmp_path):
    cfg["brands"] = cfg["brands"][:3]
    failing = cfg["brands"][1]["page_ids"][0]

    def fake_fetch(params, token, meta_cfg, max_pages=None):
        if str(failing) in params["search_page_ids"]:
            raise MetaApiError("Unknown error", code=1)
        return [{"id": "1", "ad_delivery_start_time": "2026-01-05"}]

    monkeypatch.setattr(meta_ads, "fetch_ads", fake_fetch)
    results = meta_ads.download_all(cfg, TOKEN, tmp_path)
    assert [r["brand"] for r in results] == [b["name"] for b in cfg["brands"]]
    assert results[1]["error"] == "Unknown error" and results[1]["file"] is None
    assert len(list(tmp_path.glob("*.json"))) == 2
    assert "TOTAL" in meta_ads.format_summary(results)


def test_download_all_stops_on_auth_error(cfg, monkeypatch, tmp_path):
    def fake_fetch(params, token, meta_cfg, max_pages=None):
        raise MetaApiError("Invalid OAuth access token", code=190)

    monkeypatch.setattr(meta_ads, "fetch_ads", fake_fetch)
    with pytest.raises(MetaApiError):
        meta_ads.download_all(cfg, TOKEN, tmp_path)
    assert list(tmp_path.glob("*.json")) == []


def test_connection_reset_retries(cfg, monkeypatch):
    calls = []
    ok = FakeResponse({"data": [{"id": "1"}]})

    def flaky_get(url, params=None, timeout=None):
        calls.append(url)
        if len(calls) == 1:
            raise meta_ads.requests.ConnectionError("Connection aborted")
        return ok

    monkeypatch.setattr(meta_ads.requests, "get", flaky_get)
    monkeypatch.setattr(meta_ads.time, "sleep", lambda s: None)
    ads = fetch_ads(build_params(cfg, search_terms="BYD"), TOKEN, cfg["meta"])
    assert len(ads) == 1 and len(calls) == 2


def test_download_all_skips_network_error(cfg, monkeypatch, tmp_path):
    cfg["brands"] = cfg["brands"][:2]

    def fake_fetch(params, token, meta_cfg, max_pages=None):
        if str(cfg["brands"][0]["page_ids"][0]) in params["search_page_ids"]:
            raise meta_ads.requests.ConnectionError("Connection aborted")
        return [{"id": "1"}]

    monkeypatch.setattr(meta_ads, "fetch_ads", fake_fetch)
    results = meta_ads.download_all(cfg, TOKEN, tmp_path)
    assert results[0]["error"] and results[1]["ads"] == 1
