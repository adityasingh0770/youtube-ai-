"""
Tracks which pipeline stages have already completed for today's run, so a
crashed/interrupted run can be resumed with `python main.py` instead of
starting over (and re-burning API quota on stages that already finished).
"""
import json
import os
from datetime import date

from . import config


def _today_key() -> str:
    return date.today().isoformat()


def _load() -> dict:
    if not os.path.exists(config.CHECKPOINT_FILE):
        return {}
    with open(config.CHECKPOINT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(data: dict) -> None:
    with open(config.CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def is_done(stage: str) -> bool:
    data = _load()
    return data.get(_today_key(), {}).get(stage) is not None


def load_stage_result(stage: str):
    data = _load()
    return data.get(_today_key(), {}).get(stage)


def mark_done(stage: str, result) -> None:
    data = _load()
    today = data.setdefault(_today_key(), {})
    today[stage] = result
    _save(data)


def reset_today() -> None:
    data = _load()
    data.pop(_today_key(), None)
    _save(data)
