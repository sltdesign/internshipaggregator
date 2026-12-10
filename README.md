# Internly — Internship Aggregator

An India-first, student-focused internship discovery platform. Internly collects listings from permitted company career pages and official ATS job-board endpoints, lets students search and save opportunities, and redirects applicants to the original application page.

## Current MVP features

- Student registration and login with signed JWT access tokens.
- Student profile fields: name, college, degree, graduation year, location and skills.
- Internship discovery with keyword, location, company, work-mode and stipend filters.
- Internship detail endpoint and original-source application links.
- Save/unsave internships and view a student's saved list.
- Opt-in Greenhouse and Lever public job-board adapters.
- Ingestion logs and interactive API documentation.
- React + TypeScript web interface.
- PostgreSQL + Docker Compose development environment.

## Stack

- Frontend: React, TypeScript, Vite
- Backend: Python 3.12, FastAPI, SQLAlchemy 2.x
- Database: PostgreSQL 16
- Ingestion: HTTPX adapters for permitted Greenhouse and Lever board endpoints
- Containers: Docker Compose

## Run the complete app locally

Requirements: Docker Desktop with Linux containers enabled.

1. Clone this repository.
2. From the repository root, run:

   ```bash
   docker compose up --build
   ```

3. Open the web app at http://localhost:5173.
4. Open API documentation at http://localhost:8000/docs.

The API container waits for PostgreSQL to become healthy. SQLAlchemy creates the MVP tables at API startup.

## Run backend without Docker

From the repository root:

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Without DATABASE_URL, local development uses SQLite. For PostgreSQL, set DATABASE_URL to a PostgreSQL SQLAlchemy URL.

## Run frontend separately

```bash
cd frontend
npm install
npm run dev
```

Set VITE_API_URL if the API is not at http://localhost:8000.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /auth/register | Create a student account |
| POST | /auth/login | Sign in |
| GET | /users/me | Current student profile |
| PATCH | /users/me | Update profile and skills |
| GET | /internships | Search and filter internships |
| GET | /internships/{id} | Read an internship |
| POST | /internships | Admin-key-protected manual import |
| POST | /internships/{id}/save | Toggle saved status (login required) |
| GET | /users/me/saved | List saved internships |
| POST | /admin/ingest/greenhouse/{board_token} | Import from a permitted Greenhouse board |
| POST | /admin/ingest/lever/{site} | Import from a permitted Lever site |
| GET | /admin/ingestion-logs | View recent ingestion runs |

Admin ingestion endpoints require INGESTION_API_KEY configured on the server. The MVP currently accepts this key as a query parameter; move it to a protected header/secret-management flow before public deployment.

## Ingestion limitations

The Greenhouse and Lever adapters are opt-in. Configure a board/site only after confirming that the source permits this use. Public accessibility is not blanket permission to republish. Respect provider terms, rate limits, robots policies and access controls. Do not scrape behind logins or bypass CAPTCHAs.

The current adapters filter titles containing “intern”. The MVP still needs richer classification, canonical cross-source deduplication, scheduled polling, expiry checks, source-specific company-name mapping and monitoring. No third-party boards have been enabled by default.

## Before production

This is a functional MVP scaffold, not a production-certified service. Before public launch:

- Set a strong unique JWT_SECRET and INGESTION_API_KEY.
- Use HTTPS, managed secrets, backups, database migrations and production CORS origins.
- Add rate limiting, email verification, password reset, account deletion and abuse controls.
- Add admin roles and move ingestion secrets out of query strings.
- Move ingestion to a scheduled worker/queue and use per-source polling policies.
- Add source permissions/terms review, robust deduplication and stale-listing expiry.
- Add automated integration tests, CI, observability and deployment health checks.
- Build and test in the target hosting environment.

Never commit real credentials, API keys, database passwords, access tokens or personal data.
