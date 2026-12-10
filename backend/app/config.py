"""App settings, loaded from environment variables or a .env file.

Like Laravel's config/*.php + .env: one place for anything that changes
between your laptop, tests and production.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-insecure-secret-change-me-in-env"   # 32+ bytes, like a real key


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./taxmate.db"
    secret_key: str = DEV_SECRET           # MUST be overridden in .env for real use
    access_token_expire_minutes: int = 60
    cors_origins: list[str] = ["http://localhost:5173"]   # the Vite dev server


settings = Settings()
