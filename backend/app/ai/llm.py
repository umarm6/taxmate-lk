"""Where AI models come from.

Every model goes through OpenRouter (OpenAI-compatible API), so we use
LangChain's ChatOpenAI / OpenAIEmbeddings with OpenRouter's base_url.

Routes never create models directly — they ask for a `ModelFactory` through
FastAPI dependencies. Tests swap in fakes, so tests never call a real API.
"""
from typing import Callable, Literal

from fastapi import HTTPException
from langchain_core.language_models import BaseChatModel

from app.config import settings

ModelKind = Literal["chat", "vision"]
ModelFactory = Callable[[ModelKind], BaseChatModel]
EmbedFn = Callable[[list[str]], list[list[float]]]


def _require_key() -> None:
    if not settings.ai_configured:
        raise HTTPException(status_code=503,
                            detail="AI is not configured: set OPENROUTER_API_KEY in backend/.env")


def openrouter_model(kind: ModelKind = "chat") -> BaseChatModel:
    """A LangChain chat model that talks to OpenRouter."""
    from langchain_openai import ChatOpenAI       # imported lazily: only needed when AI is used
    _require_key()
    return ChatOpenAI(
        model=settings.model_vision if kind == "vision" else settings.model_chat,
        base_url=settings.openrouter_base_url,
        api_key=settings.openrouter_api_key,
        temperature=0,                            # tax answers should be predictable
        max_tokens=settings.model_max_tokens,     # keeps each call cheap; see config.py
        timeout=60,
        max_retries=2,
        default_headers={"X-Title": "TaxMate LK"},  # optional: shows your app name on openrouter.ai
    )


def openrouter_embed(texts: list[str]) -> list[list[float]]:
    """Turn texts into embedding vectors via OpenRouter's /embeddings endpoint."""
    from langchain_openai import OpenAIEmbeddings
    _require_key()
    emb = OpenAIEmbeddings(model=settings.model_embed, base_url=settings.openrouter_base_url,
                           api_key=settings.openrouter_api_key,
                           check_embedding_ctx_length=False)   # send plain text, not OpenAI token ids
    return emb.embed_documents(texts)


def friendly_ai_error(e: Exception) -> str:
    """Turn a model-provider exception into a message a user can act on."""
    text = str(e)
    if "402" in text or "more credits" in text:
        return ("Not enough OpenRouter credit for this request. Add credit at "
                "openrouter.ai/settings/credits, or lower MODEL_MAX_TOKENS in backend/.env.")
    if "401" in text or "No auth credentials" in text or "User not found" in text:
        return "OpenRouter rejected the API key. Check OPENROUTER_API_KEY in backend/.env."
    if type(e).__name__ in ("APIConnectionError", "APITimeoutError") or "Connection error" in text:
        return ("Couldn't reach OpenRouter. Check OPENROUTER_BASE_URL is "
                "https://openrouter.ai/api/v1 and the API key has no spaces or line breaks.")
    if "429" in text:
        return "OpenRouter is rate-limiting this model. Wait a minute and try again."
    return f"{type(e).__name__}: {e}"


# ─── FastAPI dependencies (overridden in tests) ──────────────────────

def get_model_factory() -> ModelFactory:
    _require_key()            # fail fast with a clear 503 before any streaming starts
    return openrouter_model


def get_embed_fn() -> EmbedFn:
    return openrouter_embed