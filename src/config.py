"""Central configuration loaded from environment variables (.env)."""
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CACHE_DIR = os.path.join(DATA_DIR, "cache")
REPORTS_DIR = os.path.join(DATA_DIR, "reports")
CHECKPOINT_FILE = os.path.join(DATA_DIR, "checkpoint.json")

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
# "gemini-flash-latest" is Google's auto-updating alias; pin a specific model ID for reproducibility.
GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-flash-latest"

# Defaults match .env.example so the offline demo works without a .env file.
DEFAULT_CHANNEL_IDS = "UCvJJ_dzjViJCoLf5uKUTwoA,UCIALMKvObZNtJ6AmdCLP7Lg"
DEFAULT_FINANCE_TOPICS = "inflation,federal reserve,stock market,crypto"

COMPETITOR_CHANNEL_IDS = [
    c.strip() for c in (os.getenv("COMPETITOR_CHANNEL_IDS") or DEFAULT_CHANNEL_IDS).split(",") if c.strip()
]
FINANCE_TOPICS = [
    t.strip() for t in (os.getenv("FINANCE_TOPICS") or DEFAULT_FINANCE_TOPICS).split(",") if t.strip()
]

# How long cached API responses stay valid before being re-fetched.
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "3600"))

os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)
