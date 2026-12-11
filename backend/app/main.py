"""App entry point: create the FastAPI app, add middleware, plug in routers.

Run with:  uv run uvicorn app.main:app --reload   → http://localhost:8000/docs
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import auth, chat, expenses, income, invoices, tax
from app.config import DEV_SECRET, settings

log = logging.getLogger("taxmate")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once at startup (before the first request)
    if settings.secret_key == DEV_SECRET:
        log.warning("⚠️  Using the development SECRET_KEY — set SECRET_KEY in .env!")
    # Tables are now created by Alembic migrations:  uv run alembic upgrade head
    yield
    # Code after `yield` runs at shutdown (nothing to clean up yet)


app = FastAPI(
    title="TaxMate LK API",
    description="AI tax helper for Sri Lankan freelancers. Estimates only — not tax advice.",
    version="1.0.0",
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
    return {"status": "ok", "ai_configured": settings.ai_configured}


app.include_router(tax.router)
app.include_router(auth.router)
app.include_router(income.router)
app.include_router(expenses.router)
app.include_router(invoices.router)
app.include_router(chat.router)


# ─── Production: serve the built React app from the same server ──────
# One URL for everything: /api/* is the API, every other path is the React app.
# (In development Vite serves the frontend instead, so this folder doesn't exist.)
STATIC = Path(settings.static_dir)
if (STATIC / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=STATIC / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):                      # unknown API route → real 404
            raise HTTPException(status_code=404, detail="Not found")
        file = (STATIC / path).resolve()
        if path and file.is_file() and STATIC.resolve() in file.parents:
            return FileResponse(file)                    # favicon.svg etc.
        return FileResponse(STATIC / "index.html")       # React Router handles the URL
