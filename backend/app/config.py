"""App settings, loaded from environment variables or a .env file.

Like Laravel's config/*.php + .env: one place for anything that changes
between your laptop, tests and production.
"""
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-insecure-secret-change-me-in-env"   # 32+ bytes, like a real key


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ─── Core ────────────────────────────────────────────────────────
    environment: str = "development"        # set to "production" when deployed
    database_url: str = "sqlite:///./taxmate.db"
    secret_key: str = DEV_SECRET           # MUST be overridden in .env for real use
    access_token_expire_minutes: int = 60 * 24
    cors_origins: list[str] = ["http://localhost:5173"]   # the Vite dev server

    # ─── AI via OpenRouter (OpenAI-compatible API) ───────────────────
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    model_chat: str = "openai/gpt-4o-mini"         # router + agents (needs tools + structured output)
    model_vision: str = "openai/gpt-4o"            # invoice photos (needs image input)
    model_embed: str = "openai/text-embedding-3-small"
    # Cap on tokens per reply. Without it OpenRouter reserves the model's maximum
    # (16,384 for gpt-4o) and refuses the call when your credit can't cover that.
    model_max_tokens: int = 1024

    # ─── Uploads ─────────────────────────────────────────────────────
    upload_dir: str = "uploads"              # in production: a persistent volume, e.g. /data/uploads
    max_upload_mb: int = 5

    # ─── Serving the built React app (production) ───────────────────
    static_dir: str = "static"               # the Dockerfile copies frontend/dist here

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
            raise ValueError("In production SECRET_KEY must be set to a random string of 32+ characters")
        return self

    @property
    def ai_configured(self) -> bool:
        return bool(self.openrouter_api_key)


settings = Settings()
