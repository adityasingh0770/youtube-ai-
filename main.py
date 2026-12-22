"""
Entry point. Run daily (e.g. via cron or a scheduled task) to refresh
competitor + news trend data and regenerate the content-ideas report.

Usage:
    python main.py              # run the pipeline (resumes today's run if interrupted)
    python main.py --reset      # clear today's checkpoint and start fresh
"""
import argparse
import sys

from src import checkpoint, pipeline


def main():
    # Report text contains non-ASCII characters; avoid mojibake on Windows consoles.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="YouTube AI Content Orchestration Platform (basic edition)")
    parser.add_argument("--reset", action="store_true", help="Discard today's checkpoint and re-run every stage")
    args = parser.parse_args()

    if args.reset:
        checkpoint.reset_today()
        print("[main] Cleared today's checkpoint.\n")

    pipeline.run_pipeline()


if __name__ == "__main__":
    main()
