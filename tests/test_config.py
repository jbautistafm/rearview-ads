"""Tests for configuration and secrets loading."""
import pytest

from src.config import get_secret, load_config


def test_load_config_has_meta_and_brands():
    cfg = load_config()
    assert cfg["meta"]["country"] == "ES"
    assert len(cfg["brands"]) == 22
    assert all(b["page_ids"] for b in cfg["brands"])


def test_get_secret_missing_raises(monkeypatch):
    monkeypatch.delenv("META_ACCESS_TOKEN", raising=False)
    monkeypatch.setattr("src.config.load_dotenv", lambda *a, **k: None)
    with pytest.raises(RuntimeError, match="not set"):
        get_secret("META_ACCESS_TOKEN")


def test_get_secret_reads_env(monkeypatch):
    monkeypatch.setenv("META_ACCESS_TOKEN", "abc123")
    assert get_secret("META_ACCESS_TOKEN") == "abc123"
