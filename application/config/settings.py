"""Application/API settings. Database settings live under database/."""
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
import os
from application.config.env import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = PROJECT_ROOT.parent

@dataclass(frozen=True)
class Settings:
    storage: str = "auto"
    github_token: str = field(default="", repr=False)
    ai_provider: str = "openai"
    ai_api_key: str = field(default="", repr=False)
    ai_model: str = "gpt-4.1-mini"
    ai_interview_model: str = ""
    ai_interview_provider: str = ""
    ai_interview_api_key: str = field(default="", repr=False)

@lru_cache(maxsize=1)
def get_settings():
    load_dotenv(PROJECT_ROOT / ".env")
    load_dotenv(REPOSITORY_ROOT / ".env")
    provider = (os.getenv("AI_PROVIDER") or "google").strip().lower()
    if provider == "gemini": provider = "google"
    if provider not in {"openai", "google", "openrouter"}:
        raise ValueError("AI_PROVIDER must be openai, google or openrouter.")
    storage = os.getenv("APP_STORAGE", "auto").strip().lower()
    if storage not in {"auto", "local", "mysql"}:
        raise ValueError("APP_STORAGE must be auto, local or mysql.")
    return Settings(storage=storage, github_token=os.getenv("GITHUB_TOKEN", "").strip(), ai_provider=provider,
                    ai_api_key=(os.getenv("AI_API_KEY") or (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") if provider == "google" else os.getenv("OPENROUTER_API_KEY") if provider=="openrouter" else os.getenv("OPENAI_API_KEY")) or "").strip(),
                    ai_model=os.getenv("AI_MODEL","").strip() or ("gemini-flash-latest" if provider == "google" else "openrouter/free" if provider=="openrouter" else "gpt-4.1-mini"),
                    ai_interview_model=os.getenv("AI_INTERVIEW_MODEL", "").strip(),
                    ai_interview_provider=os.getenv("AI_INTERVIEW_PROVIDER", "").strip().lower(),
                    ai_interview_api_key=os.getenv("AI_INTERVIEW_API_KEY", "").strip())


def storage_backend():
    settings = get_settings()
    available = (REPOSITORY_ROOT / 'database' / 'api.py').is_file()
    if settings.storage == 'mysql':
        if not available:
            raise ValueError('MySQL mode requires the database/ package. Set APP_STORAGE=local to run the application on its own.')
        return 'mysql'
    if settings.storage == 'local':
        return 'local'
    # Preserve a configured MySQL project; an application-only checkout is local.
    return 'mysql' if available and os.getenv('DB_USER', '').strip() else 'local'
