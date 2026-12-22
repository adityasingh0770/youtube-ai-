"""
Stage 1a: pulls recent uploads from competitor channels via the YouTube
Data API v3, so the pipeline can spot what topics/formats competitors are
publishing. Falls back to bundled sample data if no YOUTUBE_API_KEY is set,
so the whole pipeline is runnable out of the box for a demo/dry run.
"""
import requests

from . import cache, config
from .retry import retry

YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"

SAMPLE_VIDEOS = [
    {"channelId": "UCvJJ_dzjViJCoLf5uKUTwoA", "title": "Fed Holds Rates Steady: What It Means For You", "publishedAt": "2026-08-16T12:00:00Z"},
    {"channelId": "UCvJJ_dzjViJCoLf5uKUTwoA", "title": "Is a Recession Coming in 2027?", "publishedAt": "2026-08-15T09:00:00Z"},
    {"channelId": "UCIALMKvObZNtJ6AmdCLP7Lg", "title": "Bitcoin Surges Past $100K — Now What?", "publishedAt": "2026-08-17T15:30:00Z"},
    {"channelId": "UCIALMKvObZNtJ6AmdCLP7Lg", "title": "Inflation Report Breakdown: August Edition", "publishedAt": "2026-08-14T08:00:00Z"},
]


@retry(max_attempts=3, base_delay=1.5, exceptions=(requests.RequestException,))
def _fetch_channel_uploads(channel_id: str, max_results: int = 10):
    if not config.YOUTUBE_API_KEY:
        return [v for v in SAMPLE_VIDEOS if v["channelId"] == channel_id]

    params = {
        "key": config.YOUTUBE_API_KEY,
        "channelId": channel_id,
        "part": "snippet",
        "order": "date",
        "maxResults": max_results,
        "type": "video",
    }
    resp = requests.get(YOUTUBE_SEARCH_URL, params=params, timeout=10)
    resp.raise_for_status()
    items = resp.json().get("items", [])
    return [
        {
            "channelId": channel_id,
            "title": it["snippet"]["title"],
            "publishedAt": it["snippet"]["publishedAt"],
        }
        for it in items
    ]


def get_competitor_uploads(channel_ids=None):
    """Returns recent uploads for each competitor channel, using the cache
    to avoid re-querying the same channel within CACHE_TTL_SECONDS."""
    channel_ids = channel_ids or config.COMPETITOR_CHANNEL_IDS
    results = {}
    for channel_id in channel_ids:
        source = "live" if config.YOUTUBE_API_KEY else "sample"
        cache_key = f"youtube:{source}:uploads:{channel_id}"
        videos, was_cached = cache.cached_call(cache_key, lambda cid=channel_id: _fetch_channel_uploads(cid))
        results[channel_id] = videos
        print(f"[youtube] {channel_id}: {len(videos)} videos ({'cache hit' if was_cached else 'fetched'})")
    return results
