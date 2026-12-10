"""App entry point: create the FastAPI app, add middleware, plug in routers.

Run with:  uv run uvicorn app.main:app --reload   → http://localhost:8000/docs
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, tax
from app.config import DEV_SECRET, settings
from app.db import create_db_and_tables

log = logging.getLogger("taxmate")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once at startup (before the first request)
    if settings.secret_key == DEV_SECRET:
        log.warning("⚠️  Using the development SECRET_KEY — set SECRET_KEY in .env!")
    create_db_and_tables()
    yield
    # Code after `yield` runs at shutdown (nothing to clean up yet)


app = FastAPI(
    title="TaxMate LK API",
    description="AI tax helper for Sri Lankan freelancers. Estimates only — not tax advice.",
    version="0.2.0",
    lifespan=lifespan,
)

# Let the React dev server (another port = another "origin") call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["system"])
def health():
    return {"status": "ok"}


app.include_router(tax.router)
app.include_router(auth.router)
