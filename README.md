# YouTube AI Content Orchestration Platform (Basic Edition)

A simplified, single-language version of a daily content-research pipeline:

- **Competitor + finance trend analysis** — pulls recent uploads from competitor YouTube channels (YouTube Data API) and recent finance headlines (NewsAPI) to spot overlapping trends.
- **Multi-stage pipeline** — collection → processing → AI analysis → report, run by `main.py` / `src/pipeline.py`. (This basic edition keeps everything in Python rather than splitting collection into a separate Node.js service, to stay simple — see "Scaling this up" below.)
- **AI agent step** — an LLM (Gemini) turns the merged signal into ranked content ideas; falls back to a local keyword-frequency heuristic if no API key is set, so the pipeline still runs offline.
- **Fault-tolerant, resumable, retry-safe** — every external API call is wrapped in an exponential-backoff retry, every API response is file-cached (`data/cache/`) to avoid re-fetching within an hour, and every pipeline stage is checkpointed (`data/checkpoint.json`) so a crashed run can be resumed with `python main.py` instead of starting over.

## Project layout

```
main.py                 CLI entry point
src/
  config.py              env var / settings loader
  cache.py                file-based response cache (TTL)
  retry.py                exponential-backoff retry decorator
  checkpoint.py           per-stage "already done today" tracking
  youtube_client.py       YouTube Data API v3 client (+ sample data fallback)
  news_client.py          NewsAPI client (+ sample data fallback)
  ai_agent.py              Gemini-based trend summarizer (+ heuristic fallback)
  pipeline.py              orchestrates the 3 stages + writes the report
data/
  cache/                  cached API responses (gitignored)
  reports/                daily JSON reports land here
  checkpoint.json          which stages finished today (gitignored)
```

## Quickstart

```bash
python3 -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python main.py
```

With no API keys configured at all, the pipeline still runs end to end using bundled sample YouTube/news data and the heuristic summarizer — useful for a quick demo. Add real keys to `.env` (`YOUTUBE_API_KEY`, `NEWS_API_KEY`, `GEMINI_API_KEY`) to pull live data and use Gemini for the content-idea ranking.

Each run writes a report to `data/reports/report-<date>.json` with the ranked content ideas.

## Resumability demo

Kill the process mid-run (e.g. `Ctrl+C` right after "Stage 1a" logs) and run `python main.py` again — you'll see stages that already completed today get skipped instead of re-run:

```
[pipeline] Stage 1a (collect_youtube): already done today, skipping.
[pipeline] Stage 1b: collecting finance news via NewsAPI...
...
```

Use `python main.py --reset` to discard today's checkpoint and force every stage to re-run.

## Scaling this up

This basic edition intentionally stays single-language and single-process. A production version would typically:

- Split collection (`youtube_client.py`, `news_client.py`) into a separate Node.js service exposing a small REST/queue interface, so ingestion can scale independently of the Python AI-analysis stage.
- Replace the file-based cache with Redis and the JSON checkpoint file with a real job-queue (e.g. BullMQ/Celery) for true concurrent, distributed retries.
- Schedule `main.py` via a cron job, GitHub Actions, or a workflow engine like Airflow/Inngest for the "automated... daily" requirement.
