"""App settings, loaded from environment variables or a .env file.

Like Laravel's config/*.php + .env: one place for anything that changes
between your laptop, tests and production.
"""
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# 32+ bytes, like a real key
DEV_SECRET = "dev-only-insecure-secret-change-me-in-env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ─── Core ────────────────────────────────────────────────────────
    environment: str = "development"        # set to "production" when deployed
    database_url: str = "sqlite:///./taxmate.db"
    # only for a VPS with a mounted volume
    allow_sqlite_in_production: bool = False
    # SEED_DEMO=true → start.sh creates the demo user
    seed_demo: bool = False
    secret_key: str = DEV_SECRET           # MUST be overridden in .env for real use
    access_token_expire_minutes: int = 60 * 24
    cors_origins: list[str] = ["http://localhost:5173"]   # the Vite dev server

    # ─── AI via OpenRouter (OpenAI-compatible API) ───────────────────
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    # router + agents (needs tools + structured output)
    model_chat: str = "openai/gpt-4o-mini"
    # invoice photos (needs image input)
    model_vision: str = "openai/gpt-4o"
    model_embed: str = "openai/text-embedding-3-small"
    # Cap on tokens per reply. Without it OpenRouter reserves the model's maximum
    # (16,384 for gpt-4o) and refuses the call when your credit can't cover that.
    model_max_tokens: int = 1024

    # ─── Uploads ─────────────────────────────────────────────────────
    # in production: a persistent volume, e.g. /data/uploads
    upload_dir: str = "uploads"
    max_upload_mb: int = 5

    # ─── Serving the built React app (production) ───────────────────
    static_dir: str = "static"               # the Dockerfile copies frontend/dist here

    @field_validator("openrouter_api_key", "openrouter_base_url", "model_chat",
                     "model_vision", "model_embed", "database_url", "secret_key", mode="before")
    @classmethod
    def strip_pasted_text(cls, v):
        """Values pasted into a dashboard often carry spaces, newlines or quotes.
        A newline in the API key breaks the HTTP header and shows up as 'Connection error'."""
        return v.strip().strip('"').strip("'").strip() if isinstance(v, str) else v

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, v: str) -> str:
        """Hosts give URLs like postgresql://... or postgres://... ; SQLAlchemy needs the
        driver named: postgresql+psycopg://..."""
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @model_validator(mode="after")
    def production_needs_real_secret(self):
        if self.environment == "production" and (self.secret_key == DEV_SECRET or len(self.secret_key) < 32):
            raise ValueError(
                "In production SECRET_KEY must be set to a random string of 32+ characters")
        if self.environment == "production" and self.database_url.startswith("sqlite") \
                and not self.allow_sqlite_in_production:
            raise ValueError("In production DATABASE_URL must point to Postgres (e.g. Neon). "
                             "SQLite inside a container is wiped on every redeploy.")
        return self

    @property
    def ai_configured(self) -> bool:
        return bool(self.openrouter_api_key)


settings = Settings()
