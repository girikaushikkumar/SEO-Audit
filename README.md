# Technical SEO Audit Tool

Full-stack take-home assignment implementation for a navigation-based technical SEO audit workflow.

## Run with Docker

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API docs: http://localhost:8000/docs

## Run Locally

Backend:

```bash
source venv/bin/activate
uvicorn backend.app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Tech Stack

- Backend: FastAPI, HTTPX, BeautifulSoup, SQLite
- Frontend: React with Vite
- Containerization: Docker Compose

The assignment document mentions Node.js for the backend, but this implementation uses FastAPI as requested. FastAPI keeps the crawler implementation compact, typed, and easy to inspect while still exposing the required `POST /audit` and `GET /audit/{audit_id}` API contract.

## API Flow

1. The user enters a URL in the React app.
2. The frontend calls `POST /audit`.
3. FastAPI fetches the homepage, detects primary navigation, audits the homepage plus same-domain navigation links, persists the result in SQLite, and returns an `audit_id`.
4. The frontend calls `GET /audit/{audit_id}` and renders summary metrics, issue counts, and expandable page-level details.

## Navigation Detection Assumptions

- The crawler uses the first `<nav>` element as primary navigation.
- If no `<nav>` exists, it falls back to `<header>`.
- If neither exists, it scans homepage links.
- Only same-domain `http` and `https` links are crawled.
- URL fragments are removed and duplicate links are skipped.
- JavaScript-rendered navigation is not executed.
- The crawl is capped at the homepage plus 12 navigation links to keep audits predictable.

## SEO Checks

For each crawled page, the backend checks:

- Title tag exists and is 30-65 characters
- Meta description exists and is 70-160 characters
- Exactly one H1
- Canonical tag presence
- Noindex meta robots
- HTTP status
- Page size greater than 2 MB
- Internal link count

## What I Would Improve with More Time

- Move audit execution to a background job queue and return a `running` status immediately.
- Add Playwright support for JavaScript-rendered navigation.
- Add robots.txt awareness, crawl-delay handling, and richer redirect reporting.
- Add authentication and audit history filters.
- Add automated frontend tests and backend unit tests for crawler edge cases.
- Fetch pages concurrently instead of one by one to improve audit performance.
- Extract richer page content during crawling and use an LLM to generate page-level summaries and higher-level content insights.