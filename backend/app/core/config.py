"""Application settings.

All configuration comes from environment variables (or a `.env` file in the
backend/ folder during local development). Nothing secret is written in code.

Usage anywhere in the app:

    from app.core.config import settings
    print(settings.database_url)
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Each attribute is read from the environment variable with the same name,
    # ignoring upper/lower case: `database_url` <- DATABASE_URL.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"

    # Required: the app refuses to start without it, instead of guessing.
    database_url: str

    # Only needed when running tests. Kept separate so tests never touch dev data.
    test_database_url: str | None = None


settings = Settings()
