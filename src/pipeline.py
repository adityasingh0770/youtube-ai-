"""
Stage 2: the pipeline orchestrator. Runs data collection, processing, and
AI analysis as separate, independently-checkpointed stages — if the process
crashes or is killed mid-run, re-running `python main.py` the same day skips
whatever already completed instead of re-fetching/re-processing everything.
"""
import json
import os
from datetime import date, datetime

from . import checkpoint, config, youtube_client, news_client, ai_agent


def stage_collect_youtube():
    if checkpoint.is_done("collect_youtube"):
        print("[pipeline] Stage 1a (collect_youtube): already done today, skipping.")
        return checkpoint.load_stage_result("collect_youtube")

    print("[pipeline] Stage 1a: collecting competitor YouTube uploads...")
    result = youtube_client.get_competitor_uploads()
    checkpoint.mark_done("collect_youtube", result)
    return result


def stage_collect_news():
    if checkpoint.is_done("collect_news"):
        print("[pipeline] Stage 1b (collect_news): already done today, skipping.")
        return checkpoint.load_stage_result("collect_news")

    print("[pipeline] Stage 1b: collecting finance news via NewsAPI...")
    result = news_client.get_finance_topic_articles()
    checkpoint.mark_done("collect_news", result)
    return result


def stage_process(youtube_data, news_data):
    """Flattens + dedupes raw API responses into simple title lists the AI
    agent step can reason over."""
    if checkpoint.is_done("process"):
        print("[pipeline] Stage 2 (process): already done today, skipping.")
        return checkpoint.load_stage_result("process")

    print("[pipeline] Stage 2: processing/normalizing collected data...")
    video_titles = sorted({v["title"] for videos in youtube_data.values() for v in videos})
    article_titles = sorted({a["title"] for articles in news_data.values() for a in articles})

    result = {"video_titles": video_titles, "article_titles": article_titles}
    checkpoint.mark_done("process", result)
    return result


def stage_ai_analysis(processed):
    if checkpoint.is_done("ai_analysis"):
        print("[pipeline] Stage 3 (ai_analysis): already done today, skipping.")
        return checkpoint.load_stage_result("ai_analysis")

    print("[pipeline] Stage 3: running AI agent to generate content ideas...")
    ideas, source = ai_agent.generate_content_ideas(processed["video_titles"], processed["article_titles"])
    result = {"ideas": ideas, "source": source}
    checkpoint.mark_done("ai_analysis", result)
    return result


def stage_report(youtube_data, news_data, processed, analysis):
    report = {
        "generated_at": datetime.now().isoformat(),
        "competitor_channels_tracked": len(youtube_data),
        "finance_topics_tracked": len(news_data),
        "videos_analyzed": len(processed["video_titles"]),
        "articles_analyzed": len(processed["article_titles"]),
        "content_ideas": analysis["ideas"],
        "ai_source": analysis["source"],
    }

    report_path = os.path.join(config.REPORTS_DIR, f"report-{date.today().isoformat()}.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    with open(report_path.replace(".json", ".md"), "w", encoding="utf-8") as f:
        f.write(render_markdown(report))

    return report, report_path


def render_markdown(report) -> str:
    """Human-readable version of the daily report (also used as the CI job summary)."""
    lines = [
        f"# Content ideas — {report['generated_at'][:10]}",
        "",
        f"Analyzed **{report['videos_analyzed']}** competitor videos from "
        f"{report['competitor_channels_tracked']} channels and **{report['articles_analyzed']}** "
        f"news articles across {report['finance_topics_tracked']} finance topics "
        f"(ideas by `{report['ai_source']}`).",
        "",
        "| Rank | Idea | Why now |",
        "|---|---|---|",
    ]
    for idea in sorted(report["content_ideas"], key=lambda i: i.get("rank", 99)):
        lines.append(f"| {idea.get('rank', '?')} | {idea['idea']} | {idea.get('reason', '')} |")
    return "\n".join(lines) + "\n"


def run_pipeline():
    """Runs the full daily pipeline end to end, stage by stage."""
    print(f"=== YouTube AI Content Orchestration Pipeline — {date.today().isoformat()} ===\n")

    youtube_data = stage_collect_youtube()
    news_data = stage_collect_news()
    processed = stage_process(youtube_data, news_data)
    analysis = stage_ai_analysis(processed)
    report, report_path = stage_report(youtube_data, news_data, processed, analysis)

    print(f"\n[pipeline] Done. Report written to {report_path}\n")
    print("Top content ideas:")
    for idea in sorted(report["content_ideas"], key=lambda i: i.get("rank", 99)):
        print(f"  {idea.get('rank', '?')}. {idea['idea']}")
        print(f"     -> {idea['reason']}")

    return report
