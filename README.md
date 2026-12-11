# 🇱🇰 TaxMate LK

An AI tax helper for Sri Lankan freelancers: track foreign income and expenses, see your estimated tax and next instalment, upload invoice photos that the AI reads for you, and chat with a team of AI agents in English, සිංහල or தமிழ்.

> ⚠️ Learning project — estimates only, not tax advice. Rules simplified for YA 2026/27.

| Part | Stack |
|---|---|
| `backend/` | FastAPI · SQLModel · Alembic · JWT auth · LangGraph multi-agent · OpenRouter |
| `frontend/` | React 19 · Vite · TypeScript · Tailwind 4 · TanStack Query · Recharts |

## Run it (two terminals)

**1 — Backend**
```bash
cd backend
uv sync
cp .env.example .env              # set SECRET_KEY and OPENROUTER_API_KEY
uv run alembic upgrade head       # create the database
uv run python -m scripts.seed_demo   # optional: demo@taxmate.lk / demo1234
uv run uvicorn app.main:app --reload
```
No OpenRouter key yet? Run `uv run python -m scripts.run_fake_ai` instead of uvicorn.

**2 — Frontend**
```bash
cd frontend
npm install
npm run dev                       # open http://localhost:5173
```

## Deploy
One Docker image serves the API and the built React app. See the Dockerfile and `railway.toml`; step-by-step guide: Railway + Neon Postgres.

## Tests
```bash
cd backend && uv run pytest       # 55 tests, no API calls (fake AI)
```
