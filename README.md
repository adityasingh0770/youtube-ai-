# YouTube AI Content Orchestration Platform

A daily content-research pipeline for a finance YouTube channel. It collects what competitors just published and what is trending in the finance news, then has an AI agent turn both into a **ranked list of content ideas**.

```
YouTube Data API ─┐
                  ├─► process / dedupe ─► AI agent (Gemini, or heuristic fallback) ─► report (JSON + Markdown)
NewsAPI ──────────┘
     every stage: retry with backoff · response cache · resumable checkpoint
```

## Features

- **Competitor and trend analysis**: recent uploads from competitor channels (YouTube Data API v3) and recent headlines per finance topic (NewsAPI).
- **Multi-stage pipeline**: collect → process → AI analysis → report, each stage checkpointed independently.
- **AI agent step**: Gemini, through the official [Google Gen AI SDK](https://pypi.org/project/google-genai/) in JSON mode, ranks content ideas. The output is validated, and if there is no key or the call fails, it falls back to a keyword-frequency heuristic.
- **Fault tolerant**:
  - **Retry-safe**: every outbound call uses exponential backoff.
  - **Cached**: responses are file-cached with a TTL to save API quota. Sample and live data are cached under separate keys, so adding a real API key never serves stale demo data.
  - **Resumable**: if a run crashes, the next `python main.py` the same day skips the stages that already finished.
- **Runs with zero API keys**: bundled sample data plus the heuristic agent make it a full offline demo.
- **Automated daily**: a GitHub Actions cron runs the pipeline, publishes the report as the job summary and uploads it as an artifact.

## Quickstart

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # optional: add API keys
python main.py
```

Each run writes `data/reports/report-<date>.json` and a readable `report-<date>.md`. An offline run (no keys) prints:

```
=== YouTube AI Content Orchestration Pipeline — 2026-12-23 ===

[pipeline] Stage 1a: collecting competitor YouTube uploads...
[youtube] UCvJJ_dzjViJCoLf5uKUTwoA: 2 videos (fetched)
[youtube] UCIALMKvObZNtJ6AmdCLP7Lg: 2 videos (fetched)
[pipeline] Stage 1b: collecting finance news via NewsAPI...
[newsapi] 'inflation': 1 articles (fetched)
...
[pipeline] Stage 3: running AI agent to generate content ideas...
[ai_agent] No GEMINI_API_KEY set — using heuristic keyword-frequency fallback.
```

## Configuration (`.env`)

| Variable | Purpose | Default |
|---|---|---|
| `YOUTUBE_API_KEY` | YouTube Data API v3 key ([console](https://console.cloud.google.com/apis/credentials)) | empty → sample videos |
| `NEWS_API_KEY` | NewsAPI key ([register](https://newsapi.org/register)) | empty → sample headlines |
| `GEMINI_API_KEY` | Gemini key ([AI Studio](https://aistudio.google.com/app/apikey)) | empty → heuristic agent |
| `GEMINI_MODEL` | Gemini model ID | `gemini-flash-latest` (Google's auto-updating alias; pin a specific model for reproducible output) |
| `COMPETITOR_CHANNEL_IDS` | Comma-separated channel IDs | two sample finance channels |
| `FINANCE_TOPICS` | Comma-separated news queries | `inflation,federal reserve,stock market,crypto` |
| `CACHE_TTL_SECONDS` | How long API responses stay cached | `3600` |

## Resumability

Kill the process mid-run (for example `Ctrl+C` after "Stage 1a") and run it again. Stages finished earlier today are skipped:

```
[pipeline] Stage 1a (collect_youtube): already done today, skipping.
[pipeline] Stage 1b: collecting finance news via NewsAPI...
```

`python main.py --reset` discards today's checkpoint and re-runs every stage.

## Daily automation (GitHub Actions)

[`.github/workflows/daily-report.yml`](.github/workflows/daily-report.yml) runs every day at 06:00 UTC, and you can also start it from the **Actions** tab. To use live data, add repository **secrets** `YOUTUBE_API_KEY`, `NEWS_API_KEY` and `GEMINI_API_KEY`. You can also set repository **variables** `COMPETITOR_CHANNEL_IDS`, `FINANCE_TOPICS` and `GEMINI_MODEL`. The ranked ideas appear in the run summary, and the JSON and Markdown files are kept as an artifact for 30 days.

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

The tests cover the retry decorator, cache hits and expiry, checkpoint round trips, the heuristic ranker, validation of the model's JSON, falling back when Gemini fails, cache-key separation between sample and live data, and a full offline pipeline run that is then resumed. CI runs them on every push and pull request.

## Project layout

```
main.py                   CLI entry point (--reset)
src/
  config.py               env-var settings
  cache.py                file-based response cache (TTL)
  retry.py                exponential-backoff retry decorator
  checkpoint.py           per-stage "already done today" tracking
  youtube_client.py       YouTube Data API v3 client (+ sample data)
  news_client.py          NewsAPI client (+ sample data)
  ai_agent.py             Gemini idea ranking (+ heuristic fallback, output validation)
  pipeline.py             stage orchestration + JSON/Markdown report
tests/                    pytest suite (offline, isolated temp dirs)
.github/workflows/        CI + daily scheduled report
data/                     cache/, reports/, checkpoint.json (all gitignored)
```

## Scaling this up

This edition stays single-language and single-process on purpose. A production version would:

- Move collection into its own service (for example Node.js behind a queue) so ingestion scales separately from analysis.
- Replace the file cache with Redis, and the JSON checkpoint with a job queue (Celery or BullMQ) for distributed retries.
- Store reports in a database and track how each idea performs once it is published.
