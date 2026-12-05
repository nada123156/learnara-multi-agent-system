"""Application settings, read from environment variables (.env in development)."""
import logging
import os
import secrets
from dataclasses import dataclass
from functools import lru_cache

try:  # python-dotenv is in requirements.txt, but don't crash if missing
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

logger = logging.getLogger(__name__)

_DEV_ENVS = {"development", "dev", "test", "testing"}


@dataclass(frozen=True)
class Settings:
    app_env: str
    database_url: str

    # --- Authentication (Person 2) ---
    jwt_secret_key: str
    jwt_algorithm: str
    access_token_expire_minutes: int
    refresh_token_expire_days: int
    password_reset_expire_minutes: int
    max_failed_logins: int
    lockout_minutes: int

    @property
    def is_development(self) -> bool:
        return self.app_env in _DEV_ENVS


@lru_cache
def get_settings() -> Settings:
    app_env = os.getenv("APP_ENV", "development").strip().lower()

    secret = os.getenv("JWT_SECRET_KEY", "").strip()
    if not secret:
        if app_env not in _DEV_ENVS:
            raise RuntimeError("JWT_SECRET_KEY must be set when APP_ENV is not development.")
        # Random per process: fine for local dev (tokens die on restart), never for production.
        secret = secrets.token_urlsafe(48)
        logger.warning("JWT_SECRET_KEY is not set; using a temporary random key (development only).")

    return Settings(
        app_env=app_env,
        database_url=os.getenv("DATABASE_URL", "").strip() or "sqlite:///./learnara_dev.db",
        jwt_secret_key=secret,
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        access_token_expire_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")),
        refresh_token_expire_days=int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7")),
        password_reset_expire_minutes=int(os.getenv("PASSWORD_RESET_EXPIRE_MINUTES", "30")),
        max_failed_logins=int(os.getenv("MAX_FAILED_LOGINS", "5")),
        lockout_minutes=int(os.getenv("LOCKOUT_MINUTES", "15")),
    )
