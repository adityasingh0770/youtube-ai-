"""
Stage 3: the "AI agent" step. Takes the merged YouTube + NewsAPI signal and
asks an LLM (Gemini) to turn it into a short list of ranked content ideas.
Falls back to a simple keyword-frequency heuristic if no GEMINI_API_KEY is
configured, so the pipeline still produces a usable report offline.
"""
import json

from . import config
from .retry import retry

PROMPT_TEMPLATE = """You are a content strategist for a finance YouTube channel.
Given the recent competitor video titles and recent finance news headlines below,
suggest 5 content ideas ranked by how timely/high-opportunity they are.

Respond with ONLY a JSON array, no markdown, no commentary, in this shape:
[{{"idea": string, "reason": string, "rank": number}}]

Competitor video titles:
{videos}

Recent finance news headlines:
{articles}
"""


def _heuristic_ideas(video_titles, article_titles):
    """Ranks topics by keyword frequency across both sources — no LLM required."""
    from collections import Counter
    import re

    STOPWORDS = {
        "the", "a", "an", "is", "in", "on", "for", "to", "of", "and", "at", "you", "your", "it",
        "what", "why", "how", "who", "are", "was", "were", "be", "with", "this", "that", "now",
        "coming", "means", "edition",
    }
    words = []
    for t in video_titles + article_titles:
        for w in re.findall(r"[a-zA-Z']+", t.lower()):
            if w not in STOPWORDS and len(w) > 2:
                words.append(w)

    top = Counter(words).most_common(5)
    ideas = []
    for rank, (word, count) in enumerate(top, start=1):
        ideas.append({
            "idea": f"Cover the '{word}' angle — mentioned {count}x across competitor videos/news today",
            "reason": f"'{word}' is trending across both YouTube competitors and finance news right now",
            "rank": rank,
        })
    if not ideas:
        ideas = [{"idea": "No strong signal today — do a general market recap", "reason": "insufficient data", "rank": 1}]
    return ideas


@retry(max_attempts=2, base_delay=2.0, exceptions=(Exception,))
def _call_gemini(prompt: str) -> str:
    # Imported lazily so the SDK is only required when a Gemini key is set.
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=config.GEMINI_API_KEY)
    response = client.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.4),
    )
    return response.text


def parse_ideas(raw: str):
    """Parses and validates the model's JSON; raises ValueError on bad output."""
    cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    data = json.loads(cleaned)
    if isinstance(data, dict):  # tolerate {"ideas": [...]} wrappers
        data = data.get("ideas", data.get("content_ideas"))
    if not isinstance(data, list) or not data:
        raise ValueError("expected a non-empty JSON array of ideas")
    ideas = []
    for i, item in enumerate(data, start=1):
        if not isinstance(item, dict) or not item.get("idea"):
            raise ValueError(f"idea #{i} is missing the 'idea' field")
        rank = item.get("rank", i)
        ideas.append({
            "idea": str(item["idea"]),
            "reason": str(item.get("reason", "")),
            "rank": int(rank) if str(rank).isdigit() else i,
        })
    return sorted(ideas, key=lambda x: x["rank"])


def generate_content_ideas(video_titles, article_titles):
    if not config.GEMINI_API_KEY:
        print("[ai_agent] No GEMINI_API_KEY set — using heuristic keyword-frequency fallback.")
        return _heuristic_ideas(video_titles, article_titles), "heuristic"

    prompt = PROMPT_TEMPLATE.format(
        videos="\n".join(f"- {t}" for t in video_titles) or "(none)",
        articles="\n".join(f"- {t}" for t in article_titles) or "(none)",
    )
    try:
        ideas = parse_ideas(_call_gemini(prompt))
        return ideas, f"gemini:{config.GEMINI_MODEL}"
    except Exception as exc:
        print(f"[ai_agent] Gemini call failed ({exc}), falling back to heuristic.")
        return _heuristic_ideas(video_titles, article_titles), "heuristic-fallback"
