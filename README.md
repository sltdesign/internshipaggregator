# Internship Aggregator

A student-first internship discovery platform, starting with India.

The platform continuously collects internship listings from permitted public sources and official job-board/ATS feeds, normalizes and deduplicates them, checks freshness, and sends students to the original application page.

## Product principles

- **Internships only** for the initial release.
- **India first**, with international coverage planned for a later phase.
- **Aggregator, not recruiter marketplace:** employers do not need to post listings manually.
- **Apply at source:** every listing retains its original source and application URL.
- **Trust and freshness:** preserve provenance, record fetch history, and expire stale listings.
- **Responsible collection:** use official APIs/feeds or permitted public pages; respect source terms, rate limits, robots policies, and access controls.

## Initial technology

- Python 3.12+
- FastAPI
- PostgreSQL
- SQLAlchemy 2.x and Alembic
- Pydantic
- HTTPX
- Pytest
- Docker (development and deployment)

A modular monolith is the starting architecture. Ingestion workers can be scaled separately as source coverage grows. Redis and Celery can be introduced when scheduled ingestion volume requires them.

## Repository layout

```text
backend/
  app/
    main.py
  database/
    schema.sql
  requirements.txt
.env.example
.gitignore
README.md
```

## Quick start

1. Create a Python virtual environment.
2. Install backend dependencies:

   ```bash
   pip install -r backend/requirements.txt
   ```

3. Copy `.env.example` to `.env` and configure the PostgreSQL connection.
4. Start the API from the repository root:

   ```bash
   uvicorn app.main:app --app-dir backend --reload
   ```

5. Open `http://127.0.0.1:8000/docs` for the interactive API docs.

The initial API is only a health-check scaffold; authentication, ingestion, search, and student features will be added incrementally.

## Data model

The initial PostgreSQL schema separates canonical internships from source listings:

- `internships` stores the consolidated internship record.
- `source_listings` stores each source's version of that record and its provenance.
- `sources` and `source_fetch_logs` track connectors and ingestion activity.
- Student, skill, saved-listing, alert, notification, and report tables support the product experience.

This separation allows multiple sources to point to one canonical internship without losing attribution or application links.

## Development status

**Phase 1 — foundation:** repository scaffold and initial database schema.

Next milestones:
1. Database connection and SQLAlchemy models.
2. Alembic migrations and automated tests.
3. Source connector interface and first permitted ATS integrations.
4. Normalization, internship classification, deduplication, and expiry.
5. Student profiles, search, saved internships, and alerts.

## Security

Never commit real credentials, API keys, database passwords, access tokens, or personal data. Keep secrets in environment variables or a secret manager.
