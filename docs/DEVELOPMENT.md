# Development guide

This guide covers local development, authentication testing without SMTP,
the test suites, browser flows, manual integration probes, and
troubleshooting.

For user-facing setup, see [`README.md`](../README.md). For deployment,
see [`docs/DEPLOYMENT.md`](DEPLOYMENT.md). For auto-apply, see
[`docs/AUTO_APPLY.md`](AUTO_APPLY.md).

## Prerequisites

- Python 3.10+ (CI and Docker use Python 3.11).
- Node.js 24 and npm (CI and Docker use Node 24).
- Git.
- Optional: Docker for containerized runs (not required for local
  development).
- Optional: Microsoft Edge or bundled Chromium for Playwright browser
  tests and the auto-apply engine.
- Optional: PostgreSQL 16 or `pgserver` for PostgreSQL integration tests.

## Development environment setup

Clone the repository and create a virtual environment:

**Windows PowerShell:**

```powershell
git clone https://github.com/ramrock08-prog/opportunity-agent.git
cd opportunity-agent

python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

**Linux/macOS:**

```bash
git clone https://github.com/ramrock08-prog/opportunity-agent.git
cd opportunity-agent

python3 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements-dev.txt
cp .env.example .env
```

`requirements-dev.txt` includes `requirements.txt` plus pytest, httpx,
Playwright, Ruff, and pgserver.

Install frontend dependencies:

```bash
cd frontend
npm install
```

Use `npm ci` for a clean install from `package-lock.json` (as CI does).

## Backend setup

Run the API from the repository root with the virtual environment active:

```bash
python -m uvicorn api:app --reload
```

Endpoints:

- API root: <http://127.0.0.1:8000/api>
- Swagger UI: <http://127.0.0.1:8000/docs>
- Health: <http://127.0.0.1:8000/api/health>

Useful backend commands:

```bash
# One discovery category, up to three Gemini extractions
python run_agent.py --category internship --limit 3

# Import curated internship datasets
python scripts/import_curated.py --country India --limit 200

# Revalidate stored records and export a backup
python clean_saved.py

# Terminal recommendations
python recommend.py

# Email digest preview (writes email_preview.html, no SMTP)
python notify.py --preview
```

`run_agent.py` accepts `--limit` from 1 to 20. The API's
`DiscoveryRequest` accepts `limit` from 1 to 10.

## Frontend setup

Start the backend first, then in a second terminal:

```bash
cd frontend
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` to
`http://127.0.0.1:8000` (configured in `frontend/vite.config.js`), so
local development uses same-origin requests and needs no CORS changes.

Other frontend commands:

```bash
npm run lint
npm run build
npm run preview
```

`npm run build` writes production assets to `frontend/dist/`, which is
ignored by Git. FastAPI serves that directory at `/` when
`SERVE_FRONTEND=1` and the directory exists.

## Environment configuration

Backend settings live in `.env` (gitignored; template in `.env.example`).
`config.py` loads `.env` with `python-dotenv`; existing shell environment
variables take precedence over values in `.env`.

Important development defaults:

| Variable | Development value | Notes |
|---|---|---|
| `APP_ENV` | `development` | Environment label |
| `GEMINI_API_KEY` | set locally | Required for live discovery and resume parsing |
| `TAVILY_API_KEY` | set locally | Required for live discovery |
| `OPPORTUNITY_DB_PATH` | `data/opportunity_agent.db` | SQLite file, relative to project root |
| `DATABASE_URL` | empty | When set, overrides SQLite |
| `AUTH_REQUIRED` | `0` | Demo workspace by default |
| `AUTH_REQUIRE_VERIFIED` | `1` | Only takes effect when `AUTH_REQUIRED=1` |
| `AUTH_DEV_SHOW_TOKENS` | `0` | **Never enable publicly** |
| `AUTH_SECRET` | empty | Set a long random value before any public deployment |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allow-list |
| `SERVE_FRONTEND` | `0` | Set to `1` to serve `frontend/dist` |
| `RATE_LIMIT_ENABLED` | `1` | Database-backed fixed-window limits |
| `TRUST_PROXY` | `0` | Set to `1` only behind a trusted proxy |
| `CURATED_CACHE_HOURS` | `24` | Curated dataset cache TTL |

Frontend configuration is optional in `frontend/.env` (template in
`frontend/.env.example`):

```text
VITE_API_BASE=
```

Leave `VITE_API_BASE` empty for the local Vite proxy or the single-origin
production build. Set it to the backend origin only when the frontend and
backend are deployed separately.

### Development vs production configuration

| Setting | Local development | Public production |
|---|---|---|
| `APP_ENV` | `development` | `production` |
| `AUTH_REQUIRED` | `0` or `1` for auth testing | `1` |
| `AUTH_REQUIRE_VERIFIED` | `0` or `1` | `1` when SMTP is configured |
| `AUTH_DEV_SHOW_TOKENS` | `1` only for local auth testing | **`0`** |
| `AUTH_SECRET` | optional local value | long random secret |
| `SENDER_EMAIL` / `SENDER_PASSWORD` | optional | configured Gmail app password |
| `PUBLIC_APP_URL` | `http://localhost:5173` | public HTTPS URL |
| `CORS_ORIGINS` | local Vite origins | exact public frontend origin |
| `SERVE_FRONTEND` | `0` (Vite dev server) | `1` for the single-container build |
| `TRUST_PROXY` | `0` | `1` behind Render or another trusted proxy |
| Storage | SQLite | PostgreSQL recommended for durable data |

## Authentication testing without SMTP

To test verified-account flows locally without a real mailbox, start the
backend with development tokens enabled.

**Windows PowerShell:**

```powershell
$env:AUTH_REQUIRED = "1"
$env:AUTH_REQUIRE_VERIFIED = "1"
$env:AUTH_DEV_SHOW_TOKENS = "1"
$env:AUTH_SECRET = "local-development-secret"
python -m uvicorn api:app --reload
```

**Linux/macOS:**

```bash
AUTH_REQUIRED=1 \
AUTH_REQUIRE_VERIFIED=1 \
AUTH_DEV_SHOW_TOKENS=1 \
AUTH_SECRET=local-development-secret \
python -m uvicorn api:app --reload
```

Leave `SENDER_EMAIL` and `SENDER_PASSWORD` unset. Then:

1. Open the frontend (`npm run dev` in `frontend/`).
2. Register a new account. The API returns
   `status: "verification_sent"` without a session token.
3. With SMTP unset and `AUTH_DEV_SHOW_TOKENS=1`, the registration screen
   shows a **Verify now (development)** button, and the API response
   includes `dev_verification_token`.
4. Verification consumes the token, marks the email verified, and starts
   a session.
5. Test password reset: `POST /api/auth/forgot-password` returns
   `dev_reset_token` when dev tokens are enabled; the UI shows a
   development reset action. Resetting revokes existing sessions.
6. Confirm logout revokes the current session and old tokens return
   `401`.

> **Warning:** `AUTH_DEV_SHOW_TOKENS` must never be enabled on a public
> deployment. It exposes account verification and password-reset tokens
> in API responses. Public deployments should configure Gmail SMTP with
> `SENDER_EMAIL` and `SENDER_PASSWORD` and set
> `AUTH_DEV_SHOW_TOKENS=0`.

For the public demo configuration, see
[`docs/DEPLOYMENT.md`](DEPLOYMENT.md#email-configuration).

## Development verification tokens

How the development token flow works:

- Verification tokens are 32-byte URL-safe random strings, stored only
  as SHA-256 hashes in `auth_tokens`, valid for 24 hours, and single-use.
- Password-reset tokens have the same format and storage, valid for 30
  minutes, and single-use.
- Creating a new token for the same user and purpose deletes any earlier
  unused token for that purpose, so older links stop working.
- With `AUTH_DEV_SHOW_TOKENS=1`, the API includes:
  - `dev_verification_token` in `POST /api/auth/register` (when
    verification is required) and `POST /api/auth/resend-verification`
    (when a token was created);
  - `dev_reset_token` in `POST /api/auth/forgot-password` (when a token
    was created).
- With `AUTH_DEV_SHOW_TOKENS=0`, tokens are delivered only by email and
  never returned in responses.

The tokens are account credentials. Treat them like passwords and do not
log or share them.

## Local test execution

Run the backend suite from the repository root:

```bash
python -m pytest
```

Verified results in this repository state:

| Command / condition | Result |
|---|---|
| `python -m pytest` without `TEST_POSTGRES_URL` | **119 passed, 4 skipped** |
| Full suite with `TEST_POSTGRES_URL` pointing at PostgreSQL 16 | **123 passed** |
| `python scripts/test_postgres.py` | **4 passed** |

The suite has **123 tests total**: **119 SQLite-compatible tests** and
**4 PostgreSQL-specific integration tests** in `tests/test_postgres.py`.
Without a PostgreSQL URL, those 4 tests are skipped. With a PostgreSQL
URL, all 123 pass.

Useful focused runs:

```bash
python -m pytest tests/test_api.py -q
python -m pytest tests/test_auth_api.py -q
python -m pytest tests/test_autoapply.py -q
python -m pytest -k "not postgres" -q
```

Optional lint and compile checks:

```bash
# Ruff configuration is in ruff.toml (line length 79; legacy agent.py and scripts/manual excluded)
python -m ruff check .

# Matches the CI compile step
python -m compileall -q . -x "\.venv|node_modules|__pycache__"
```

Frontend checks:

```bash
cd frontend
npm run lint
npm run build
```

CI runs backend pytest on SQLite, PostgreSQL integration tests
(`tests/test_postgres.py`) against a `postgres:16` service, and frontend
`npm ci`, lint, and build. See `.github/workflows/tests.yml`.

## PostgreSQL integration testing

`tests/test_postgres.py` contains four integration tests covering:

1. Opportunity storage round trip.
2. User, bookmark, profile, and session round trip.
3. Authenticated API flow (register, bookmark, `/api/auth/me`).
4. Rate-limit counters and discovery lock behavior.

They are skipped unless `TEST_POSTGRES_URL` is set.

### Local script with pgserver

`scripts/test_postgres.py` starts a temporary PostgreSQL server with
`pgserver` and runs only `tests/test_postgres.py`:

```bash
python scripts/test_postgres.py
```

This is a **subset** of the full suite (4 tests), not a third test count.
By default, data is stored in `opportunity-agent-pgdata` under the system
temporary directory; set `PGSERVER_DATA` to choose another location:

```bash
PGSERVER_DATA=/path/to/pgdata python scripts/test_postgres.py
```

On Windows PowerShell:

```powershell
$env:PGSERVER_DATA = "C:\path\to\pgdata"
python scripts/test_postgres.py
```

### Full suite against PostgreSQL

To run all 123 tests with PostgreSQL enabled, start a PostgreSQL server
and set `TEST_POSTGRES_URL`:

```bash
TEST_POSTGRES_URL=postgresql://user:password@localhost:5432/opportunity_test python -m pytest
```

On Windows PowerShell:

```powershell
$env:TEST_POSTGRES_URL = "postgresql://user:password@localhost:5432/opportunity_test"
python -m pytest
```

The tests in `tests/test_postgres.py` drop and recreate their tables in
the target database; point `TEST_POSTGRES_URL` at a disposable test
database, never at real data. Tests that use the `isolated_db` fixture
explicitly remove `DATABASE_URL` and use a temporary SQLite file.

CI provides a `postgres:16` service with database `opportunity_test` and
runs `python -m pytest tests/test_postgres.py -q`.

## Playwright browser testing

Two end-to-end browser scripts live in `scripts/` and are not part of
`pytest`. Both use Playwright with `channel="msedge"`, so Microsoft Edge
must be installed. Install Playwright first:

```bash
python -m pip install -r requirements-dev.txt
playwright install
```

> Both scripts were executed locally against disposable SQLite databases
> and passed. They require running backend and Vite servers and Microsoft
> Edge; the steps below describe their requirements.

### `scripts/e2e_bookmarks.py`

Requires:

- FastAPI backend on `127.0.0.1:8000` in demo mode (the script uses the
  demo workspace API directly).
- Vite dev server on `127.0.0.1:5173`.

Start both servers, then run:

```bash
python scripts/e2e_bookmarks.py
```

The flow verifies save, page refresh persistence, saved view, remove,
detail drawer, and a mocked link check. It records the original bookmark
list and restores it through the API after the run.

### `scripts/e2e_auth.py`

Requires:

- An auth-enabled backend on port `8001` with:

  ```text
  AUTH_REQUIRED=1
  AUTH_REQUIRE_VERIFIED=1
  AUTH_DEV_SHOW_TOKENS=1
  AUTH_SECRET=<local test secret>
  SENDER_EMAIL / SENDER_PASSWORD unset (development token mode)
  ```

- A Vite server on port `5174` started with
  `VITE_API_BASE=http://127.0.0.1:8001`.

Example (PowerShell, second terminal):

```powershell
$env:AUTH_REQUIRED = "1"
$env:AUTH_REQUIRE_VERIFIED = "1"
$env:AUTH_DEV_SHOW_TOKENS = "1"
$env:AUTH_SECRET = "local-e2e-secret"
python -m uvicorn api:app --port 8001
```

```powershell
# frontend/ directory
$env:VITE_API_BASE = "http://127.0.0.1:8001"
npm run dev -- --port 5174
```

Then run:

```bash
python scripts/e2e_auth.py
```

The flow verifies registration, required email verification through the
development token, profile onboarding, mocked resume import, logout,
password reset, login, and restored profile data. It creates a new test
account in the target database; use a disposable local database.

## Manual integration probes

Credit-consuming probes live in `scripts/manual/` and are deliberately
excluded from `pytest` (`pytest.ini` sets `testpaths = tests`). Run them
individually only when you intend to spend Tavily or Gemini credits:

| Script | Purpose |
|---|---|
| `scripts/manual/test_tavily.py` | Check the Tavily API key and basic search request |
| `scripts/manual/test_gemini.py` | Check the Gemini API key and model generation |
| `scripts/manual/test_search_results.py` | Run internship search and print results |
| `scripts/manual/test_ai.py` | Run search and Gemini opportunity extraction |

```bash
python scripts/manual/test_tavily.py
python scripts/manual/test_gemini.py
python scripts/manual/test_search_results.py
python scripts/manual/test_ai.py
```

They require `GEMINI_API_KEY` and/or `TAVILY_API_KEY` in `.env` or the
environment.

## Troubleshooting

| Problem | Cause / fix |
|---|---|
| PowerShell blocks `.venv\Scripts\Activate.ps1` | Use the interpreter directly: `.\.venv\Scripts\python.exe -m pytest` and `.\.venv\Scripts\python.exe -m uvicorn api:app --reload`. Alternatively, for the current PowerShell process only: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate. |
| PowerShell blocks the `npm` script wrapper | Run `npm.cmd install`, `npm.cmd run dev`, `npm.cmd run lint`, or `npm.cmd run build` in that shell. This is a local Windows execution-policy workaround, not required in general documentation. |
| `Missing required setting: GEMINI_API_KEY` or discovery returns `502` | Add `GEMINI_API_KEY` and `TAVILY_API_KEY` to `.env` (or the environment) and restart the backend. Browsing stored data and curated import do not need them. |
| Frontend shows a connection problem | Confirm the backend is running on `127.0.0.1:8000`; Vite proxies `/api` there. Check `/api/health` directly. |
| CORS errors when running frontend and backend on separate origins | Add the frontend origin to `CORS_ORIGINS`, set `VITE_API_BASE` for the frontend, and restart both. |
| Backend port already in use | Stop the other process or choose another port. If you change the backend port, update the Vite proxy target in `frontend/vite.config.js` or point `VITE_API_BASE` at the new origin. |
| Registration returns `503` | Verification is required but email delivery is not configured. Set `SENDER_EMAIL`/`SENDER_PASSWORD` or, for local development only, set `AUTH_DEV_SHOW_TOKENS=1`. |
| `AUTH_SECRET` warning in `/api/health` | `AUTH_REQUIRED=1` is using the development fallback secret. Set a long random `AUTH_SECRET`. |
| `401` after login or refresh | The token may be expired or revoked. Default lifetime is `AUTH_TOKEN_MINUTES=10080`; logout and password reset revoke sessions immediately. |
| PostgreSQL tests are skipped | `TEST_POSTGRES_URL` is not set. Run `python scripts/test_postgres.py` or set the variable to a disposable PostgreSQL database. |
| `scripts/test_postgres.py` fails to start PostgreSQL | Ensure `pgserver` is installed from `requirements-dev.txt` and `PGSERVER_DATA` points to a writable directory. |
| Auto-apply says Playwright is missing | Run `python -m pip install -r requirements-dev.txt` and `playwright install`, or install Microsoft Edge for the default channel. |
| Auto-apply says disabled | Set `"enabled": true` in `autoapply.json` or pass `--force`. See [`docs/AUTO_APPLY.md`](AUTO_APPLY.md#troubleshooting). |
| SQLite `database is locked` | SQLite serializes writes and waits up to 5 seconds. Stop concurrent writers or use PostgreSQL for higher concurrency. |
| Browser tests cannot find Edge | Install Microsoft Edge, or adjust the `channel="msedge"` launch in the script for your local browser setup. |
| Resume import returns `503` | `GEMINI_API_KEY` is not configured for resume extraction. Fill the profile manually or set the key. |

## Verification notes

The following were verified locally during the documentation revision
(Python 3.10.11, Node 24.21.0, Windows):

- `python -m pytest` → 119 passed, 4 skipped.
- Full suite with `TEST_POSTGRES_URL` (via `pgserver`) → 123 passed.
- `python scripts/test_postgres.py` → 4 passed.
- `python -m ruff check .` → all checks passed.
- `npm run lint` and `npm run build` in `frontend/` → passed.
- `python scripts/e2e_bookmarks.py` → passed against a disposable SQLite
  database (18 opportunity cards; bookmark, refresh, detail drawer, mocked
  link check, apply, tracker, and note-persistence flow; original
  bookmarks and applications restored).
- `python scripts/e2e_auth.py` → passed against a disposable SQLite
  database (auth screen, registration, email verification, profile
  onboarding, mocked resume import, logout, password reset, login, and
  restored profile).
- `python scripts/test_postgres.py` → 4 passed using the portable
  temporary data directory.
- Single-origin production path (`SERVE_FRONTEND=1` with built
  `frontend/dist`) → `/` returned the React HTML, `/api/health` returned
  `status: ok` with `storage: sqlite`, and `/api/opportunities` returned
  stored records.
- Docker was not available, so Docker build/run and Compose files were
  not executed.
