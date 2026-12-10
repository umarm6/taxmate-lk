# TaxMate LK — backend (FastAPI)

```bash
uv sync                                  # install
cp .env.example .env                     # then set SECRET_KEY
uv run alembic upgrade head              # create / update database tables
uv run pytest -v                         # 52 tests
uv run uvicorn app.main:app --reload     # http://localhost:8000/docs
```

## Without an OpenRouter key (free, for UI work)
```bash
uv run python -m scripts.seed_demo       # demo user: demo@taxmate.lk / demo1234
uv run python -m scripts.run_fake_ai     # API with scripted fake AI on :8000
```

## Database changes (Alembic)
```bash
# 1. edit a model in app/models/
uv run alembic revision --autogenerate -m "describe the change"
# 2. READ the generated file in migrations/versions/ and fix anything odd
uv run alembic upgrade head              # apply
uv run alembic downgrade -1              # undo the last one
```

## Layout
| Folder | What lives there |
|---|---|
| `app/tax/` | Pure tax logic + rules (no web, no DB) |
| `app/models/` | Database tables |
| `app/auth/` | Password hashing, JWT, `CurrentUser` |
| `app/income/` | Ledger schemas + service (business logic) |
| `app/expenses/`, `app/invoices/`, `app/chat/` | Schemas + services for each feature |
| `app/ai/` | OpenRouter models, prompts, tools, the LangGraph graph, RAG, vision |
| `app/api/` | Thin HTTP routes |
| `scripts/` | Demo data + fake-AI server |
| `migrations/` | Alembic migrations |
