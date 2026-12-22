import json
import os

import pytest

from src import ai_agent, cache, checkpoint, config, pipeline
from src.retry import retry


def test_retry_recovers_then_gives_up(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    calls = {"n": 0}

    @retry(max_attempts=3, base_delay=0.01, exceptions=(ValueError,))
    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise ValueError("transient")
        return "ok"

    assert flaky() == "ok" and calls["n"] == 3

    @retry(max_attempts=2, base_delay=0.01, exceptions=(ValueError,))
    def always_fails():
        raise ValueError("down")

    with pytest.raises(ValueError):
        always_fails()


def test_cache_hit_and_expiry():
    fetches = []
    value, hit = cache.cached_call("k", lambda: fetches.append(1) or {"a": 1})
    assert value == {"a": 1} and hit is False
    value, hit = cache.cached_call("k", lambda: fetches.append(1) or {"a": 2})
    assert value == {"a": 1} and hit is True and len(fetches) == 1
    assert cache.get("k", ttl_seconds=-1) is None  # expired


def test_checkpoint_round_trip_and_reset():
    assert not checkpoint.is_done("collect")
    checkpoint.mark_done("collect", {"x": 1})
    assert checkpoint.is_done("collect")
    assert checkpoint.load_stage_result("collect") == {"x": 1}
    checkpoint.reset_today()
    assert not checkpoint.is_done("collect")


def test_heuristic_ranks_shared_keywords():
    ideas = ai_agent._heuristic_ideas(["Inflation report today"], ["Inflation cools", "Bitcoin rally"])
    assert ideas[0]["rank"] == 1 and "inflation" in ideas[0]["idea"]
    assert ai_agent._heuristic_ideas([], [])[0]["reason"] == "insufficient data"


def test_parse_ideas_validates_model_output():
    raw = '```json\n[{"idea": "B", "reason": "r", "rank": 2}, {"idea": "A", "reason": "r", "rank": 1}]\n```'
    assert [i["idea"] for i in ai_agent.parse_ideas(raw)] == ["A", "B"]
    assert ai_agent.parse_ideas('{"ideas": [{"idea": "X"}]}')[0]["rank"] == 1
    with pytest.raises(ValueError):
        ai_agent.parse_ideas("[]")
    with pytest.raises(ValueError):
        ai_agent.parse_ideas('[{"reason": "no idea field"}]')


def test_gemini_failure_falls_back(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "fake")
    monkeypatch.setattr(ai_agent, "_call_gemini", lambda prompt: "not json")
    ideas, source = ai_agent.generate_content_ideas(["Fed holds rates"], ["Fed signals patience"])
    assert source == "heuristic-fallback" and ideas


def test_sample_cache_not_reused_once_live_key_added():
    from src import youtube_client
    youtube_client.get_competitor_uploads()
    keys = {json.load(open(os.path.join(config.CACHE_DIR, f)))["key"] for f in os.listdir(config.CACHE_DIR)}
    assert all(k.startswith("youtube:sample:") for k in keys)


def test_pipeline_end_to_end_offline_and_resumes(capsys):
    report = pipeline.run_pipeline()
    assert report["videos_analyzed"] == 4 and report["ai_source"] == "heuristic"
    files = sorted(os.listdir(config.REPORTS_DIR))
    assert any(f.endswith(".json") for f in files) and any(f.endswith(".md") for f in files)

    capsys.readouterr()
    pipeline.run_pipeline()
    out = capsys.readouterr().out
    assert out.count("already done today, skipping") == 4
