import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_data(tmp_path, monkeypatch):
    """Point cache/checkpoint/report paths at a temp dir and force offline mode."""
    cache_dir, reports_dir = tmp_path / "cache", tmp_path / "reports"
    cache_dir.mkdir()
    reports_dir.mkdir()
    monkeypatch.setattr(config, "CACHE_DIR", str(cache_dir))
    monkeypatch.setattr(config, "REPORTS_DIR", str(reports_dir))
    monkeypatch.setattr(config, "CHECKPOINT_FILE", str(tmp_path / "checkpoint.json"))
    for key in ["YOUTUBE_API_KEY", "NEWS_API_KEY", "GEMINI_API_KEY"]:
        monkeypatch.setattr(config, key, "")
    monkeypatch.setattr(config, "COMPETITOR_CHANNEL_IDS", ["UCvJJ_dzjViJCoLf5uKUTwoA", "UCIALMKvObZNtJ6AmdCLP7Lg"])
    monkeypatch.setattr(config, "FINANCE_TOPICS", ["inflation", "crypto"])
    return tmp_path
