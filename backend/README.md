# Backend

FastAPI service for the Technical SEO Audit assignment.

## Run locally

From the project root:

```bash
source venv/bin/activate
uvicorn backend.app.main:app --reload
```

Then open:

- API: http://127.0.0.1:8000
- Health check: http://127.0.0.1:8000/health
- Docs: http://127.0.0.1:8000/docs

## API

- `POST /audit` with `{ "url": "https://example.com" }`
- `GET /audit/{audit_id}`

Audit results are persisted to SQLite at `backend/data/audits.db`.
