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
