"""Central configuration. API keys are read from environment variables only."""
import os
from pathlib import Path

try:  # python-dotenv is optional; the app still works without it
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except Exception:
    pass

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# MOCK_DB_PATH lets the tests use a throw-away database.
DB_PATH = Path(os.getenv("MOCK_DB_PATH", DATA_DIR / "interview.db"))

CATEGORIES = [
    "Python Developer", "Data Analyst", "Data Scientist", "SQL Developer",
    "Power BI Developer", "HR Interview", "Technical Interview",
]
DIFFICULTIES = ["Easy", "Medium", "Hard"]
EXPERIENCE_LEVELS = ["Fresher", "0-2 years", "2-5 years", "5+ years"]
CRITERIA = ["Accuracy", "Technical Knowledge", "Grammar", "Communication", "Relevance"]


def get_gemini_key() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()


def get_openai_key() -> str:
    return os.getenv("OPENAI_API_KEY", "").strip()


def gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()


def openai_model() -> str:
    return os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
