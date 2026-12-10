# BUDDY — Your Internship Discovery Companion

An India-first, student-focused internship discovery platform. BUDDY collects listings from permitted company career pages and official ATS job-board endpoints, lets students search and save opportunities, and redirects applicants to the original application page.

## Current MVP features

- Student registration and login with signed JWT access tokens.
- Student profile fields: name, college, degree, graduation year, location and skills.
- Internship discovery with keyword, location, company, work-mode and stipend filters.
- Internship detail endpoint and original-source application links.
- Save/unsave internships and view a student's saved list.
- Opt-in Greenhouse, Lever and Ashby public job-board adapters.
- Configurable scheduled source polling (every six hours by default when sources are configured).
- Automatic reactivation of refreshed listings and deactivation of listings missing from a successful full source snapshot.
- Ingestion logs and interactive API documentation.
- React + TypeScript web interface.
- PostgreSQL + Docker Compose development environment.

## Stack

- Frontend: React, TypeScript, Vite
- Backend: Python 3.12, FastAPI, SQLAlchemy 2.x
- Database: PostgreSQL 16
- Ingestion: HTTPX adapters for permitted Greenhouse, Lever and Ashby public job-board endpoints
- Containers: Docker Compose

## Run the complete app locally

Requirements: Docker Desktop with Linux containers enabled.

1. Clone this repository.
2. Copy `.env.example` to `.env` (the included values are for local development only).
3. From the repository root, run:

   ```bash
   docker compose up --build
   ```

4. Open the web app at http://localhost:5173.
5. Open API documentation at http://localhost:8000/docs.

The API container waits for PostgreSQL to become healthy. SQLAlchemy creates the MVP tables at API startup. The `/health` endpoint checks both the API process and database connection.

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


## Deploy BUDDY publicly (Render + Neon)

The repository includes a Render Blueprint and a single-origin Docker image. The frontend and API are served by the same service, so browser requests use the same domain.

1. Create a PostgreSQL project on [Neon](https://console.neon.tech/). Copy its pooled or direct connection string and retain the `sslmode=require` parameter.
2. Open [Render's Blueprint deploy flow](https://render.com/deploy?repo=https://github.com/sltdesign/internshipaggregator) and connect the GitHub repository.
3. Render reads `render.yaml`. When prompted for `DATABASE_URL`, paste the Neon connection string. Render generates separate production values for `JWT_SECRET` and `INGESTION_API_KEY`.
4. Deploy the service. Wait for the `/health` check to pass, then open the public `onrender.com` URL shown in the Render dashboard.
5. Add permitted ATS board identifiers to the service's `BUDDY_GREENHOUSE_BOARDS`, `BUDDY_LEVER_SITES` or `BUDDY_ASHBY_BOARDS` environment variables. Do not configure sources until their terms permit this use.

The free Render web service sleeps after 15 minutes without inbound traffic and can take about a minute to wake. Neon Free currently provides 1 GB storage per project and 100 compute-hours per month; monitor usage and keep backups before inviting real users. Free Render Postgres is not used here because it expires after 30 days.

The initial deployment has an empty internship database until you configure at least one permitted source and its first import completes. The service's ingestion key is stored in Render environment settings; use it only from trusted admin tooling, never in the frontend.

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
| POST | /admin/ingest/ashby/{board_name} | Import from a permitted Ashby board |
| GET | /admin/ingestion-logs | View recent ingestion runs |

Admin ingestion endpoints require `INGESTION_API_KEY` configured on the server and supplied using the `X-Ingestion-Key` HTTP header. Never put this key in a URL or expose it in browser-side code.

## Ingestion limitations

The Greenhouse, Lever and Ashby adapters are opt-in. Configure a board/site only after confirming that the source permits this use. Public accessibility is not blanket permission to republish. Respect provider terms, rate limits, robots policies and access controls. Do not scrape behind logins or bypass CAPTCHAs.

The current adapters include roles whose title or (for Ashby) employment type identifies them as internships. They store listing metadata and the original application URL, not the employer's full job-description text. Each board/site must be explicitly configured and reviewed before use; no third-party boards are enabled by default. For a starter example, `groww` is a Greenhouse board whose official careers page currently lists a Content Intern role; verify the employer's terms before enabling it. To test that source locally, add this to `.env` after your review:

```dotenv
BUDDY_GREENHOUSE_BOARDS=groww
```

Set comma-separated board/site identifiers in `BUDDY_GREENHOUSE_BOARDS`, `BUDDY_LEVER_SITES` and `BUDDY_ASHBY_BOARDS` in your local `.env` file. When at least one source is configured, the API starts a background poll one minute after startup and repeats every `INGESTION_INTERVAL_HOURS` (default six hours). The MVP still needs richer internship classification, canonical cross-source deduplication, source-specific company-name mapping and production monitoring.

## Before production

This is a functional MVP scaffold, not a production-certified service. Before public launch:

- Set a strong unique JWT_SECRET and INGESTION_API_KEY.
- Use HTTPS, managed secrets, backups, database migrations and production CORS origins.
- Add rate limiting, email verification, password reset, account deletion and abuse controls.
- Add admin roles and move ingestion secrets out of query strings.
- Move ingestion from the in-process scheduler to a dedicated worker/queue as traffic and source volume grow, and use per-source polling policies.
- Add source permissions/terms review, robust deduplication and stale-listing expiry.
- Expand automated integration tests, CI, observability and deployment health checks.
- Build and test in the target hosting environment.

Never commit real credentials, API keys, database passwords, access tokens or personal data.


## Local ingestion smoke test

After starting the stack, you can import from a Greenhouse board or Lever site that you are authorized to use. Run these commands from a terminal, replacing the board/site token with a reviewed source:

```bash
curl -X POST "http://localhost:8000/admin/ingest/greenhouse/BOARD_TOKEN" \
  -H "X-Ingestion-Key: local-ingestion-key-change-me"

curl -X POST "http://localhost:8000/admin/ingest/lever/SITE_NAME" \
  -H "X-Ingestion-Key: local-ingestion-key-change-me"
```

Check the import history with:

```bash
curl "http://localhost:8000/admin/ingestion-logs" \
  -H "X-Ingestion-Key: local-ingestion-key-change-me"
```

The local key above is only for the Docker development environment. Use a unique, high-entropy secret outside local development.


## Desktop application (Windows / macOS / Linux)

BUDDY can be packaged as a native desktop application using Electron. The desktop client bundles the React dashboard and connects to the hosted API at `https://buddy.onrender.com` by default. Set `VITE_API_URL` before building if your production API uses a different URL.

### Build locally

Requirements: Node.js 22+ and npm.

```bash
npm install
npm run build:desktop
```

Installers are written to the root `release/` folder.

Platform-specific commands:

```bash
npm run dist:win
npm run dist:mac
npm run dist:linux
```

Build Windows installers on Windows, macOS installers on macOS, and Linux AppImages on Linux for the most reliable native packaging. The GitHub Actions desktop workflow builds all three platforms and uploads the installers as downloadable workflow artifacts.

The desktop shell uses context isolation, disables Node integration in the renderer, opens external application links in the system browser, and uses a restrictive navigation policy. The app needs an internet connection to access internships, accounts and saved roles. It is not an offline-first client.
