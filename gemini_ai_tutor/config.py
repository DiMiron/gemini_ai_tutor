import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
)

DATABASE_PATH = BASE_DIR / "ai_tutor.db"

CACHE_TTL_HOURS = 24

GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL")
