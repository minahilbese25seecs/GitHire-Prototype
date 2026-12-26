"""Load project-local .env without overriding process environment variables."""
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
import os
import re
from database.member_4_integration.env import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]

@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_user: str
    db_password: str = field(repr=False)
    db_name: str = "githire"
    db_connect_timeout: int = 10
    def mysql_options(self) -> dict:
        return {"host": self.db_host, "port": self.db_port, "user": self.db_user,
                "password": self.db_password, "database": self.db_name,
                "connection_timeout": self.db_connect_timeout,
                "charset": "utf8mb4", "collation": "utf8mb4_0900_ai_ci",
                "autocommit": False}

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")
    port = int(os.getenv("DB_PORT", "3306"))
    timeout = int(os.getenv("DB_CONNECT_TIMEOUT", "10"))
    name = os.getenv("DB_NAME", "githire").strip()
    if not 1 <= port <= 65535 or not 1 <= timeout <= 120:
        raise ValueError("DB_PORT must be 1–65535 and DB_CONNECT_TIMEOUT 1–120.")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name):
        raise ValueError("DB_NAME must be a simple SQL identifier (up to 64 characters).")
    return Settings(db_host=os.getenv("DB_HOST", "127.0.0.1").strip(), db_port=port,
                    db_user=os.getenv("DB_USER", "githire_app").strip(),
                    db_password=os.getenv("DB_PASSWORD", ""), db_name=name,
                    db_connect_timeout=timeout)