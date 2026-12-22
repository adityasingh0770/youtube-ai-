"""
Stage 1b: pulls recent finance-topic headlines from NewsAPI, so the pipeline
can cross-reference what's trending in the news against what competitors
are already covering on YouTube. Falls back to bundled sample data if no
NEWS_API_KEY is set.
"""
import requests

from . import cache, config
from .retry import retry

NEWS_EVERYTHING_URL = "https://newsapi.org/v2/everything"

SAMPLE_ARTICLES = {
    "inflation": [
        {"title": "US Inflation Cools Slightly in July Report", "publishedAt": "2026-08-17T10:00:00Z", "source": "Reuters"},
    ],
    "federal reserve": [
        {"title": "Federal Reserve Signals Patience on Rate Cuts", "publishedAt": "2026-08-16T14:00:00Z", "source": "Bloomberg"},
    ],
    "stock market": [
        {"title": "Stock Market Rallies on Tech Earnings Beat", "publishedAt": "2026-08-15T18:00:00Z", "source": "CNBC"},
    ],
    "crypto": [
        {"title": "Bitcoin Tops $100K Amid ETF Inflows", "publishedAt": "2026-08-17T09:00:00Z", "source": "CoinDesk"},
    ],
}


@retry(max_attempts=3, base_delay=1.5, exceptions=(requests.RequestException,))
def _fetch_topic_articles(topic: str, page_size: int = 10):
    if not config.NEWS_API_KEY:
        return SAMPLE_ARTICLES.get(topic, [])

    params = {
        "apiKey": config.NEWS_API_KEY,
        "q": topic,
        "sortBy": "publishedAt",
        "pageSize": page_size,
        "language": "en",
    }
    resp = requests.get(NEWS_EVERYTHING_URL, params=params, timeout=10)
    resp.raise_for_status()
    articles = resp.json().get("articles", [])
    return [
        {
            "title": a["title"],
            "publishedAt": a["publishedAt"],
            "source": a.get("source", {}).get("name", "unknown"),
        }
        for a in articles
    ]


def get_finance_topic_articles(topics=None):
    """Returns recent articles per finance topic, cached to respect NewsAPI's
    rate limits on repeated runs."""
    topics = topics or config.FINANCE_TOPICS
    results = {}
    for topic in topics:
        source = "live" if config.NEWS_API_KEY else "sample"
        cache_key = f"newsapi:{source}:topic:{topic}"
        articles, was_cached = cache.cached_call(cache_key, lambda t=topic: _fetch_topic_articles(t))
        results[topic] = articles
        print(f"[newsapi] '{topic}': {len(articles)} articles ({'cache hit' if was_cached else 'fetched'})")
    return results
