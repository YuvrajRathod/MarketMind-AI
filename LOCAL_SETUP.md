# MarketMind AI — Local Setup

## Prerequisites

- Python 3.12
- uv
- PostgreSQL
- Groq API key

## 1. Install Dependencies

```bash
uv sync
```

## 2. Environment Configuration

Create `.env` using `.env.example` as a reference.

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
GROQ_WORKER_MODEL=openai/gpt-oss-20b
DATABASE_URL=postgresql+psycopg://YOUR_USERNAME@/marketmind_ai
MARKETMIND_USERNAME=local_user
```

Replace YOUR_USERNAME with your PostgreSQL username.
Never commit actual credentials.

## 3. PostgreSQL Setup

```bash
brew services start postgresql@17
```

For first-time setup only:

```bash
createdb marketmind_ai
uv run alembic upgrade head
```

## 4. Start Backend — Terminal 1

```bash
uv run uvicorn marketmind_ai.api.app:app --host 127.0.0.1 --port 8000
```

Swagger: http://127.0.0.1:8000/docs

## 5. Start Frontend — Terminal 2

```bash
uv run streamlit run frontend/app.py
```

Dashboard: http://127.0.0.1:8501

## 6. Start Scheduler — Optional Terminal 3

```bash
uv run python -m marketmind_ai.scheduler
```

- Daily IPO report: 09:00 AM IST
- Alert monitoring: Every 15 minutes

The scheduler must remain running.

## 7. Run CLI — Optional

```bash
uv run python -m marketmind_ai.main
```

Example commands:

```text
help
profile
watchlist
memory show
report ipo open mainboard
alerts check
ingest RHP Carlsberg India Limited
exit
```

## 8. Prospectus RAG

Index the required prospectus using the ingestion UI
or CLI before asking document-specific questions.

Existing indexed documents do not require re-indexing.
Automatic document discovery and ingestion may fail.

## 9. Run Smoke Tests

Keep the backend running.

```bash
uv run python tests/frontend_smoke_test.py
```

## 10. Stop Application

Press Ctrl+C in each running server terminal.

## Cost

No mandatory paid infrastructure is required for local
execution within available free-tier limits.
