# Opportunity Agent

[![CI](https://github.com/ramrock08-prog/opportunity-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/ramrock08-prog/opportunity-agent/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)

**An AI-powered opportunity discovery platform for students.**

- Repository: <https://github.com/ramrock08-prog/opportunity-agent>
- Live demo: <https://opportunity-agent-v39s.onrender.com>

## Overview

Opportunity Agent searches the web for internships, hackathons, jobs,
scholarships, fellowships, competitions, and research programs; extracts
structured records with Gemini; validates and deduplicates them; stores
them in SQLite or PostgreSQL; and ranks them against a student profile in
a React dashboard.

An optional **local auto-apply engine** can fill and submit applications
on supported official ATS career pages without per-application approval.
It refuses job boards that prohibit automation and is not part of the
deployed web service. See [`docs/AUTO_APPLY.md`](docs/AUTO_APPLY.md).

> **Data-quality principle:** Opportunity Agent does not claim an
> opportunity is "verified open". Link checks prove only that a page
> responded. Deadline, eligibility, and open/closed status must be
> confirmed on the official page.

## Problem statement

Student opportunities are scattered across company career sites, job
boards, listing repositories, and social posts. The same role appears in
multiple places, deadlines and eligibility are often missing or stale,
and generic search results are hard to compare against a student's
skills, interests, and location preferences.

Opportunity Agent addresses this by:

- searching with profile-aware queries and official career-site filters;
- extracting structured records from source snippets with evidence;
- rejecting malformed, low-confidence, or stale records;
- deduplicating by URL and by title plus organization;
- ranking opportunities transparently against the student profile; and
- keeping the student's profile, bookmarks, and application tracker
  private to their account.

## Key features

### Discovery and AI

- Profile-aware Tavily search across seven opportunity categories:
  internship, hackathon, job, scholarship, fellowship, competition, and
  research.
- Deep internship/job search with official-career queries, directory
  filtering, and configurable Gemini extraction limits (1–10 via the API,
  1–20 via the CLI).
- Candidate history so repeated searches keep finding new listings.
- Curated internship import from open-source Summer 2027 listing datasets
  (SimplifyJobs and vanshb03), filtered for India/remote, undergraduate
  eligibility, and profile relevance.
- Curated dataset caching (`CURATED_CACHE_HOURS`, default 24 hours).
- Gemini structured extraction with strict anti-hallucination rules and
  verbatim evidence snippets.
- Deadlines are only accepted when the source supports them.
- Rule-based validation (URLs, category, confidence, date format, past
  deadlines, training/course listings, social-media-only application
  links).
- URL and title/organization deduplication.
- Optional on-demand link verification with honest status reporting.
- SSRF protection: verification only fetches stored URLs on public hosts
  and re-checks every redirect.

### Web application

- Responsive React dashboard with a collapsible mobile sidebar.
- Search, category filters, and advanced work-mode, deadline, skills,
  location, and application-status filters.
- Personalized "For you" ranking with transparent reasons,
  synonym-aware interest matching, and skill matching even when a source
  omits the required-skills list.
- Save/unsave opportunities with persistent per-user bookmarks.
- Application tracker with interested/applied/interview/offer/rejected
  stages and private notes.
- Saved opportunities and Applications views with live counts.
- Closing-within-7-days radar and deadline-aware sorting.
- Skill-match and skill-gap comparison against the profile.
- Similar-opportunity suggestions and shareable links.
- One-click **Apply** button that opens the official application page and
  marks the opportunity as applied in the tracker.
- Curated internship import from the dashboard.
- Opportunity detail drawer with eligibility, skills, stipend, evidence,
  source/application links, and a manual link check.
- First-run profile onboarding for new accounts.
- Resume/CV upload (PDF, DOCX, TXT, 5 MB limit) that auto-fills the
  profile with Gemini, available from onboarding and an always-visible
  Import resume button.
- Automatic internship/job discovery after the first profile save.
- Profile editor for degree, branch, year, contact details, skills,
  interests, locations, remote preference, and categories.
- Profile-strength panel with a completeness score and suggestions.
- **Load more** pagination (24 cards at a time) for large result sets.
- Loading, empty, error, and backend-offline states.

### Accounts and security

- Optional JWT authentication (`AUTH_REQUIRED=1`).
- PBKDF2-SHA256 password hashing with per-password salt (260,000
  iterations).
- Email verification with single-use, expiring, hashed tokens.
- Password reset with session revocation.
- Account lockout after five failed sign-ins for 15 minutes.
- Revocable server-side sessions, so logout works immediately.
- Database-backed rate limits on registration, login, verification,
  password reset, discovery, curated import, resume import, and link
  checks.
- Strict per-user profiles, bookmarks, applications, and
  recommendations.
- Demo workspace when authentication is disabled.
- Secrets stay server-side; the frontend never receives API keys.

### Operations

- SQLite for a single instance or PostgreSQL via `DATABASE_URL`.
- Automatic legacy JSON import and schema migrations (schema version 6).
- Transactional writes and a cross-process database discovery lock.
- HTML email digest (`notify.py --preview` / `--send`).
- Verification and reset emails through Gmail SMTP.
- GitHub Actions scheduled discovery with JSON snapshot persistence.
- Docker multi-stage build; Render blueprint included.

### Autonomous applications (optional, local)

The auto-apply engine is an operator CLI that runs locally; the public
web service never launches a browser. When enabled, it submits
applications **without per-application approval**.

- **Supported ATS hosts:** Greenhouse, Lever, Ashby, Workable,
  SmartRecruiters, Recruitee, Jobvite, and Breezy.
- **Refused hosts:** LinkedIn, Indeed, Glassdoor, ZipRecruiter, Monster,
  Dice, Unstop, Internshala, Naukri, Wellfound, and Handshake are skipped
  with a reason. Other hosts are unsupported and skipped.
- **Safeguards:** `enabled` defaults to `false`; per-run (`max_per_run`)
  and daily (`daily_cap`) caps; already-applied deduplication; `--plan`
  previews without a browser; `--dry-run` fills forms without submitting;
  CAPTCHAs and unknown required questions produce `needs_review` instead
  of guesses.
- **Outcomes:** every attempt is logged as `submitted`, `filled`,
  `needs_review`, `failed`, or `skipped`. A confirmed submission marks
  the application tracker as `applied`.

Read the complete guide in [`docs/AUTO_APPLY.md`](docs/AUTO_APPLY.md)
before enabling submission.

## Screenshots and live demo

![Opportunity Agent dashboard](docs/screenshots/dashboard.png)

*Dashboard: category navigation, profile-aware ranking, filters, saved
opportunities, and the application tracker.*

![Opportunity detail drawer](docs/screenshots/opportunity-detail.png)

*Opportunity detail drawer: eligibility, skills, evidence, source and
application links, and manual link verification.*

**Live demo:** <https://opportunity-agent-v39s.onrender.com>

The live feed is updated through scheduled discovery and curated dataset
imports. The public demo is deployed on a free Render web instance; see
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for its PostgreSQL
configuration and production checklist. The free web instance sleeps
after inactivity, so a GitHub Actions keep-alive workflow pings
`/api/health` every 10 minutes.

## System architecture

```mermaid
flowchart LR
    subgraph Discovery["Discovery pipelines"]
        GH["GitHub Actions scheduled discovery"] --> T["Tavily Search"]
        T --> G["Gemini Extraction"]
        G --> V["Validation"]
        V --> D["Deduplication"]
        C["Curated internship datasets"] --> D
    end

    D --> DB[("SQLite / PostgreSQL")]
    DB --> API["FastAPI REST API"]
    API --> AUTH["Optional JWT auth"]
    API --> VER["On-demand link verification"]
    API --> UI["React dashboard"]
    UI --> USER["Student browser"]
    DB --> AA["Local auto-apply CLI (optional)"]
    AA --> ATS["Official ATS pages via Playwright"]
    AA --> DB
```

**Discovery flow:** Tavily Search → Gemini Extraction → Validation →
Deduplication → Database → FastAPI → React Dashboard.

- The scheduled workflow in `.github/workflows/schedule.yml` runs
  `run_agent.py`, exports a portable `opportunities.json` snapshot, and
  commits the updated snapshot back to the repository.
- The curated import path reads maintained open-source listing datasets,
  normalizes and filters them, and merges them through the same
  deduplication and storage layer.
- The API serves validated opportunities, per-user profiles, bookmarks,
  applications, recommendations, and discovery actions.
- The optional local auto-apply CLI reads the same database, drives a
  Playwright browser, writes an `auto_apply_runs` log, and updates the
  application tracker. It is not exposed by any API route.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for request flows,
schema, trust boundaries, and design trade-offs.

## Technology stack

| Layer | Technologies |
|---|---|
| Backend | Python 3.10+ (CI and Docker use 3.11), FastAPI 0.143.0, Pydantic 2.14.0, Uvicorn 0.54.0 |
| AI and search | Gemini via `google-genai` 2.29.0, Tavily Search API via `requests` |
| Auth and security | PyJWT 2.10.1 (HS256), PBKDF2-HMAC-SHA256, database-backed rate limits |
| Storage | SQLite (default), PostgreSQL 16 via `DATABASE_URL` and `psycopg` 3.3.9 |
| Document parsing | `pypdf` 7.1.0, `python-docx` 1.2.0, `python-multipart` 0.0.32 |
| Frontend | React 19.2, Vite 8.3, JavaScript, CSS, ESLint 10 |
| Auto-apply | Playwright 1.65.2 (local CLI only) |
| Testing and tooling | pytest 9.2.0, httpx 0.28.1, pgserver 0.1.4, Ruff 0.17.5 |
| Deployment and CI | Docker multi-stage build (Node 24 → Python 3.11), Docker Compose, Render, GitHub Actions |

## Repository structure

```text
opportunity-agent/
├── api.py                     FastAPI app, Pydantic schemas, auth dependency, routes
├── config.py                  Environment configuration
├── auth.py                    PBKDF2 hashing, JWT sessions, verification/reset tokens
├── auth_emails.py             Verification and reset email content
├── mailer.py                  Gmail SMTP delivery
├── rate_limit.py              Database-backed fixed-window rate limiter
├── database.py                SQLite/PostgreSQL adapter, schema, migrations
├── storage.py                 Opportunity repository + JSON export
├── bookmarks.py               Per-user bookmark repository
├── profile.py                 Per-user profile model + repository
├── application_tracker.py     Per-user application tracker
├── opportunity.py             Opportunity dataclass and allowed types
├── search.py                  Tavily queries and search
├── ai.py                      Gemini extraction and resume profile parsing
├── resume.py                  PDF/DOCX/TXT text extraction
├── validator.py               Rule-based data validation
├── dedup.py                   URL and title/organization deduplication
├── verification.py            SSRF-aware on-demand link checks
├── scorer.py                  Transparent 0–100 relevance scoring
├── text_utils.py              Text normalization helpers
├── locks.py                   Cross-process database locks
├── discovery_state.py         Candidate history for repeated discovery
├── curated.py                 Curated internship dataset import
├── run_agent.py               Discovery pipeline CLI
├── recommend.py               Terminal recommendation CLI
├── notify.py                  HTML email digest CLI
├── clean_saved.py             Revalidate records and export JSON backup
├── autoapply.py               Auto-apply settings, ATS classification, planning, run log
├── autoapply_browser.py       Playwright driver and ATS form handling
├── auto_apply.py              Auto-apply CLI
├── autoapply.json.example     Auto-apply configuration template
├── agent.py                   Legacy original scout, retained for history
├── hackathons.json            Legacy data file for agent.py
├── opportunities.json         Portable opportunity snapshot used by scheduled discovery
├── requirements.txt           Runtime dependencies
├── requirements-dev.txt       Development and test dependencies
├── pytest.ini                 Pytest configuration
├── ruff.toml                  Ruff lint configuration
├── Dockerfile                 Multi-stage frontend + backend image
├── docker-compose.yml         Single-service Docker + SQLite volume
├── docker-compose.postgres.yml Docker + PostgreSQL 16
├── render.yaml                Render deployment blueprint
├── .env.example               Environment variable template
├── .github/
│   └── workflows/
│       ├── tests.yml          CI: backend, PostgreSQL, frontend lint/build
│       ├── schedule.yml       Scheduled discovery + snapshot commit + optional digest
│       └── keepalive.yml      Pings the Render health endpoint
├── frontend/
│   ├── src/
│   │   ├── App.jsx            Dashboard shell, data loading, filters, navigation
│   │   ├── AuthScreen.jsx     Sign-in, registration, verification, reset
│   │   ├── OpportunityCard.jsx
│   │   ├── OpportunityDetail.jsx
│   │   ├── ProfileEditor.jsx
│   │   ├── api.js             API base, token storage, fetch helpers
│   │   └── utils.js           Date, deadline, host, and URL helpers
│   ├── public/                Static assets
│   ├── vite.config.js         Dev proxy to FastAPI
│   ├── package.json           Frontend scripts and dependencies
│   └── README.md              Frontend-specific notes
├── scripts/
│   ├── test_postgres.py       Runs PostgreSQL integration tests via pgserver
│   ├── import_curated.py      Curated import CLI
│   ├── e2e_bookmarks.py       Playwright bookmark/details flow
│   ├── e2e_auth.py            Playwright auth/onboarding flow
│   └── manual/                Credit-consuming Tavily/Gemini probes
├── tests/                     123 tests: 119 SQLite-compatible + 4 PostgreSQL integration
├── docs/
│   ├── ARCHITECTURE.md        System design, schema, trust boundaries
│   ├── API.md                 Complete API reference
│   ├── AUTO_APPLY.md          Auto-apply engine guide
│   ├── DEVELOPMENT.md         Development, testing, troubleshooting
│   ├── DEPLOYMENT.md          Render, Docker, PostgreSQL deployment
│   ├── PRODUCT.md             Product research and comparison
│   ├── INTERVIEW.md           Demo and interview guide
│   └── screenshots/           Dashboard and detail-drawer screenshots
├── CHANGELOG.md
├── CONTRIBUTING.md
├── AGENTS.md                  Maintenance rules and checklists
├── LICENSE
└── README.md
```

Runtime files such as `data/opportunity_agent.db`, `data/curated_cache/`,
`autoapply.json`, `autoapply_report.json`, `profile.json`, `bookmarks.json`,
`email_preview.html`, `frontend/dist/`, and `*.log` are generated locally
and ignored by Git.

## Prerequisites

- **Python 3.10+** (CI and Docker use Python 3.11).
- **Node.js 24 and npm** (used by CI and the Dockerfile; `package-lock.json`
  is committed).
- **Git**.
- **API keys for live discovery:** `GEMINI_API_KEY` and `TAVILY_API_KEY`.
  Browsing stored opportunities, the dashboard, and curated imports work
  without them.
- **Optional Gmail SMTP credentials** for verification, password-reset,
  and digest emails (`SENDER_EMAIL` and `SENDER_PASSWORD`; `RECEIVER_EMAIL`
  for digests).
- **Optional PostgreSQL** via `DATABASE_URL`; SQLite is the default.
- **Optional Docker** for containerized runs. See
  [Deployment](#deployment).
- **Optional Playwright and Microsoft Edge** (or bundled Chromium) for the
  local auto-apply engine and browser tests.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/ramrock08-prog/opportunity-agent.git
cd opportunity-agent
```

### 2. Backend

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY and TAVILY_API_KEY.
```

**Linux/macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements.txt

cp .env.example .env
# Edit .env and set GEMINI_API_KEY and TAVILY_API_KEY.
```

If PowerShell blocks virtual-environment activation, call
`.\.venv\Scripts\python.exe` directly instead of activating; see
[`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md#troubleshooting).

### 3. Frontend

```bash
cd frontend
npm install
```

Use `npm ci` instead of `npm install` if you want a clean install from
`package-lock.json` (as CI does).

## Environment configuration

Copy `.env.example` to `.env` and adjust values for your environment.
Never commit `.env` or real credentials.

| Variable | Purpose | Default |
|---|---|---|
| `GEMINI_API_KEY` | Gemini extraction and resume parsing | required for discovery and resume import |
| `GEMINI_MODEL` | Gemini model ID | `gemini-3.5-flash-lite` |
| `TAVILY_API_KEY` | Web search | required for discovery |
| `APP_ENV` | Application environment label | `development` |
| `OPPORTUNITY_DB_PATH` | SQLite file path | `data/opportunity_agent.db` |
| `DATABASE_URL` | PostgreSQL URL; overrides SQLite when set | empty |
| `CORS_ORIGINS` | Comma-separated allowed browser origins | `http://localhost:5173,http://127.0.0.1:5173` |
| `SERVE_FRONTEND` | Serve `frontend/dist` from FastAPI | `0` |
| `PUBLIC_APP_URL` | Base URL used in account emails | `http://localhost:5173` |
| `AUTH_REQUIRED` | Require sign-in for user data | `0` |
| `AUTH_REQUIRE_VERIFIED` | Require a verified email in auth mode | `1` |
| `AUTH_DEV_SHOW_TOKENS` | Expose verification/reset tokens for local testing | `0` |
| `AUTH_SECRET` | JWT signing secret | empty (development fallback; set in production) |
| `AUTH_TOKEN_MINUTES` | Session lifetime in minutes | `10080` (7 days) |
| `CURATED_CACHE_HOURS` | Curated dataset cache lifetime in hours | `24` |
| `RATE_LIMIT_ENABLED` | Database-backed rate limiting | `1` |
| `TRUST_PROXY` | Trust `X-Forwarded-For` behind a proxy | `0` |
| `SENDER_EMAIL` | Gmail sender for account and digest email | optional |
| `SENDER_PASSWORD` | Gmail app password | optional |
| `RECEIVER_EMAIL` | Digest recipient | optional |

The frontend has its own optional `.env` with `VITE_API_BASE` (see
`frontend/.env.example`). Leave it empty for the local Vite proxy or the
single-origin production build; set it when the frontend and backend are
deployed separately.

Generate a production signing secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

> **Warning:** `AUTH_DEV_SHOW_TOKENS=1` exposes verification and
> password-reset tokens in API responses. Use it only for local
> development. Never enable it on a public deployment; configure Gmail
> SMTP instead. See
> [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md#authentication-testing-without-smtp).

## Running locally

Start the backend from the repository root with the virtual environment
active:

```bash
python -m uvicorn api:app --reload
```

- API: <http://127.0.0.1:8000>
- Interactive Swagger docs: <http://127.0.0.1:8000/docs>
- Health check: <http://127.0.0.1:8000/api/health>

By default `AUTH_REQUIRED=0`, so the app runs in demo mode and uses the
local demo workspace. The frontend calls `/api/auth/status` to decide
whether to show the dashboard directly or the sign-in screen.

In a second terminal, start the frontend:

```bash
cd frontend
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` to
`http://127.0.0.1:8000`, so no CORS setup is needed for local
development.

### Production-style local run

Build the frontend and serve it from FastAPI:

```bash
cd frontend
npm run build
cd ..
```

**Windows PowerShell:**

```powershell
$env:SERVE_FRONTEND = "1"
python -m uvicorn api:app --host 0.0.0.0 --port 8000
```

**Linux/macOS:**

```bash
SERVE_FRONTEND=1 python -m uvicorn api:app --host 0.0.0.0 --port 8000
```

FastAPI serves `frontend/dist` at `/` when `SERVE_FRONTEND=1` and the
build directory exists.

## Usage examples

The commands below assume the virtual environment is active and run from
the repository root.

```bash
# One category, three Gemini extractions maximum (CLI allows 1-20)
python run_agent.py --category internship --limit 3

# Revalidate stored records and export a JSON backup
python clean_saved.py

# Rank current opportunities in the terminal
python recommend.py

# Import curated internship datasets
python scripts/import_curated.py --country India --limit 200

# Preview the email digest without sending
python notify.py --preview

# Send the digest (requires Gmail variables)
python notify.py --send
```

`run_agent.py` revalidates existing records before saving, so expired or
malformed rows do not accumulate. The curated import uses no Tavily or
Gemini credits; it reads maintained listing datasets and applies
India/remote, undergraduate, and profile-relevance filters.

### Auto-apply examples

Install the development dependencies and browser driver first, and
configure `autoapply.json` from `autoapply.json.example`:

```bash
python -m pip install -r requirements-dev.txt
playwright install

cp autoapply.json.example autoapply.json   # Windows: Copy-Item
# Edit autoapply.json: set resume_path and your explicit answers.

# Preview the plan without opening a browser
python auto_apply.py --plan

# Fill forms without submitting
python auto_apply.py --dry-run

# Autonomous submission (requires "enabled": true, or --force)
python auto_apply.py --force --limit 5
```

> `--force` overrides the disabled configuration setting. Because
> `submit` defaults to `true`, `--force` without `--dry-run` can submit
> applications immediately. Review `--plan` and `--dry-run` first and
> read [`docs/AUTO_APPLY.md`](docs/AUTO_APPLY.md).

## API overview

The API is built with FastAPI. Interactive Swagger documentation is
available at `/docs` when the backend is running.

| Area | Endpoints | Authentication |
|---|---|---|
| Meta and health | `GET /`, `GET /api`, `GET /api/health`, `GET /api/auth/status` | Public |
| Accounts | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/verify-email`, `POST /api/auth/resend-verification`, `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`, `POST /api/auth/logout`, `GET /api/auth/me` | Public; logout and me require User |
| Opportunities | `GET /api/opportunities`, `POST /api/opportunities/verify`, `POST /api/discover`, `POST /api/discover/curated` | Public for listing; User for actions |
| Profile | `GET /api/profile`, `PUT /api/profile`, `POST /api/profile/import-resume` | User |
| Bookmarks | `GET /api/bookmarks`, `POST /api/bookmarks`, `DELETE /api/bookmarks?url=...` | User |
| Applications | `GET /api/applications`, `PUT /api/applications`, `DELETE /api/applications?url=...` | User |
| Recommendations | `GET /api/recommendations` | User |

**"User"** means the demo user when `AUTH_REQUIRED=0`, or a valid bearer
token when `AUTH_REQUIRED=1`. In auth mode, send
`Authorization: Bearer <token>`; missing, invalid, revoked, or expired
tokens return `401`, and unverified accounts return `403` when
`AUTH_REQUIRE_VERIFIED=1`.

See [`docs/API.md`](docs/API.md) for the complete endpoint reference,
request and response shapes, error codes, rate limits, and examples.

## Database and data model

SQLite is the default storage backend. Setting `DATABASE_URL` switches to
PostgreSQL through the same repository layer. On first use the database
creates its schema, applies migrations, imports the legacy
`opportunities.json` snapshot once when empty, and migrates legacy
`profile`/`bookmarks` tables into the demo account.

Schema version 6 contains:

| Table | Purpose |
|---|---|
| `opportunities` | Shared validated opportunity corpus (`payload` JSON plus indexed `source_key`, `type`) |
| `users` | Accounts, password hashes, verification and lockout state |
| `user_profiles` | Per-user profile payload |
| `user_bookmarks` | Per-user saved opportunity URLs |
| `sessions` | Revocable server-side JWT sessions |
| `auth_tokens` | Hashed single-use verification and reset tokens |
| `rate_limits` | Fixed-window counters |
| `discovery_locks` | Cross-process discovery lock with expiry |
| `discovery_candidates` | Candidate history for repeated discovery |
| `application_status` | Per-user application tracker rows and notes |
| `auto_apply_runs` | Auto-apply attempt log and daily-cap accounting |
| `schema_meta` | Applied schema version metadata |

`Opportunity` records contain: title, type, organization, description,
source and application URLs, deadline, start date, location, remote flag,
eligibility, required skills, fields, degree and year requirements,
stipend, prize money, source, confidence, verbatim evidence, and deadline
evidence.

Relevance scoring is deliberately transparent:

| Component | Maximum points |
|---|---|
| Selected opportunity type | 20 |
| Interest matches | 35 |
| Skill matches | 20 |
| Location match | 15 |
| Remote preference | 10 |
| Extraction confidence | 10 |

The final score is normalized to 0–100 over the components that apply.
It is a **relevance estimate**, not an eligibility decision. See
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md#recommendation-scoring).

## Security

Implemented controls:

- `.env`, local profile, bookmarks, auto-apply settings/reports, database
  files, and runtime logs are gitignored.
- Auto-apply stores no credentials, never solves a CAPTCHA, refuses hosts
  that prohibit automation, and runs only as a local CLI.
- Passwords use PBKDF2-SHA256 with random salts (260,000 iterations).
- JWT sessions are signed, expiring, and revocable server-side.
- Email verification and password reset use single-use, expiring, hashed
  tokens.
- Five failed sign-ins trigger a 15-minute account lockout.
- Database-backed rate limits cover registration, login, verification,
  password reset, discovery, curated import, resume import, and link
  checks.
- Per-user queries prevent cross-account profile, bookmark, application,
  and recommendation access.
- API keys never reach the browser; auth tokens are sent as headers.
- CORS uses an explicit allow-list.
- Link verification rejects private, loopback, link-local, reserved, and
  multicast hosts after DNS resolution and re-checks every redirect to
  reduce SSRF risk.
- Frontend HTML escapes untrusted opportunity text through React; email
  HTML escapes dynamic values.
- PostgreSQL is supported through the same tested repository layer.

Security limitations:

- No MFA/WebAuthn and no admin console.
- Rate limiting is fixed-window and database-backed, not a distributed
  Redis limiter.
- Gmail SMTP deliverability depends on the account's app-password setup.
- There is no account email-change flow and no data-export/delete
  workflow.
- SQLite serializes writes; use PostgreSQL for higher concurrency.
- `AUTH_DEV_SHOW_TOKENS` must never be enabled on a public deployment.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md#trust-boundaries) for
the trust-boundary table and authentication design.

## Testing

Install the development dependencies, then run the backend suite:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

Verified test structure and results in this repository state:

| Run | Result |
|---|---|
| Full suite without `TEST_POSTGRES_URL` (SQLite) | **119 passed, 4 skipped** |
| Full suite with `TEST_POSTGRES_URL` set (PostgreSQL 16) | **123 passed** |
| PostgreSQL-only test file (`tests/test_postgres.py`) | **4 tests** |

- The suite contains **123 tests total**: **119 SQLite-compatible tests**
  plus **4 PostgreSQL-specific integration tests**.
- Without a PostgreSQL URL, the 4 PostgreSQL tests are skipped, so the
  SQLite run reports **119 passed, 4 skipped**.
- With `TEST_POSTGRES_URL` pointing at a running PostgreSQL database, all
  **123 tests pass**.
- `python scripts/test_postgres.py` starts a temporary PostgreSQL server
  with `pgserver` and runs **only `tests/test_postgres.py` (4 tests)**.
  It is a subset of the full suite, not a third test count. Set
  `PGSERVER_DATA` to choose its data directory.

Frontend checks:

```bash
cd frontend
npm run lint
npm run build
```

Both pass locally. CI (`.github/workflows/tests.yml`) runs three jobs:
backend pytest on SQLite, PostgreSQL integration tests
(`tests/test_postgres.py`) against a `postgres:16` service, and frontend
`npm ci`, lint, and build.

Two Playwright browser scripts cover end-to-end flows:

- `scripts/e2e_bookmarks.py` — save, refresh, saved view, remove, detail
  drawer, and mocked link check.
- `scripts/e2e_auth.py` — registration, required email verification,
  profile onboarding, resume import, logout, password reset, login, and
  restored profile.

They require running backend and Vite servers plus Microsoft Edge
(`channel="msedge"`), and are not part of `pytest`. Both scripts were
executed locally against disposable SQLite databases and passed. Setup
details are in
[`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md#playwright-browser-testing).

Credit-consuming Tavily/Gemini probes live in `scripts/manual/` and are
deliberately excluded from `pytest`. See
[`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md#manual-integration-probes).

## Deployment

### Render

The live demo is configured in `render.yaml` as a Render Docker web
service with:

- health check `/api/health`;
- generated `AUTH_SECRET`;
- rate limiting enabled and `TRUST_PROXY=1`;
- secret prompts for Gemini, Tavily, and email credentials;
- SQLite fallback at `/app/data/opportunity_agent.db` for ephemeral
  instances.

The public demo runs with `AUTH_REQUIRE_VERIFIED=0` so visitors can create
an account without an SMTP mailbox. For durable accounts, bookmarks, and
tracker data, attach a Render PostgreSQL instance and set `DATABASE_URL`
to its internal connection string. Full instructions, production
checklist, backups, and smoke tests are in
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

### Docker

> **Docker support is configured in the repository but has not been
> independently verified in the current environment.** The equivalent
> single-origin path (built frontend served by FastAPI with
> `SERVE_FRONTEND=1`) was verified locally.

Build and run with SQLite and a persistent volume:

```bash
docker build -t opportunity-agent .

docker run --rm -p 8000:8000 --env-file .env -e SERVE_FRONTEND=1 -e AUTH_REQUIRED=1 -v opportunity_data:/app/data opportunity-agent
```

Or use the included Compose files:

```bash
# Single service with SQLite volume at /app/data
docker compose up --build

# App + PostgreSQL 16
POSTGRES_PASSWORD=choose-a-strong-password docker compose -f docker-compose.postgres.yml up --build
```

The image builds the React frontend with Node 24, installs Python
dependencies into a Python 3.11 runtime image, sets `SERVE_FRONTEND=1`
and `APP_ENV=production`, and serves the app and API from port 8000.
SQLite requires a persistent volume at `/app/data`. See
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for environment configuration,
PostgreSQL deployment, and verification steps.

### GitHub Actions

| Workflow | Trigger | Purpose |
|---|---|---|
| `.github/workflows/tests.yml` | Push and pull request | Backend tests, PostgreSQL integration tests, frontend lint and build |
| `.github/workflows/schedule.yml` | Daily at 06:00 UTC and manual dispatch | Runs `run_agent.py` for one category, exports `opportunities.json`, commits the snapshot, and optionally sends the digest |
| `.github/workflows/keepalive.yml` | Every 10 minutes and manual dispatch | Pings the Render `/api/health` endpoint |

The scheduled discovery workflow skips cleanly when `GEMINI_API_KEY` or
`TAVILY_API_KEY` secrets are missing. The live feed is updated through
scheduled discovery and curated dataset imports.

## Known limitations

- Search snippets can be incomplete; extraction may miss facts.
- A reachable URL does not prove a role is open.
- Eligibility and deadlines are only as reliable as the source snippet.
- Discovery quality depends on Tavily ranking and Gemini extraction.
- The app intentionally keeps records with unknown deadlines rather than
  inventing one; validation rejects only dates that are malformed or in
  the past.
- Existing stored records may contain older encoding artifacts; new
  records are cleaned automatically.
- Curated import quality depends on upstream open-source listing
  datasets and their freshness.
- Auto-apply submits only on supported ATS career pages. Job boards that
  forbid automation are refused, so coverage depends on where a listing
  is hosted.
- Auto-apply cannot solve CAPTCHAs or assessments; those applications
  stop at `needs_review`.
- ATS forms change over time; a changed form degrades to `needs_review`
  rather than recording an unconfirmed submission.
- Auto-apply answers come only from the profile and explicit
  `autoapply.json` answers; the engine does not invent answers.
- The auto-apply CLI operates on the demo user workspace (user id `1`),
  not on arbitrary authenticated web accounts.
- Docker support is configured but has not been independently verified in
  the current environment.
- The public Render deployment requires your own Render account, database
  configuration, and secrets; availability depends on the hosting
  provider and external services.
- No MFA/WebAuthn, admin console, email-change flow, or data
  export/delete workflow is implemented.

Always verify eligibility, deadlines, and application status on the
official page before applying.

Future development priorities will be tracked through GitHub Issues.

## Documentation

| Document | Contents |
|---|---|
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Request flows, schema, portability layer, scoring, trust boundaries, design trade-offs |
| [`docs/API.md`](docs/API.md) | Complete API reference: endpoints, auth, bodies, responses, errors, rate limits |
| [`docs/AUTO_APPLY.md`](docs/AUTO_APPLY.md) | Auto-apply architecture, configuration, CLI flags, safeguards, logs, troubleshooting |
| [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) | Development setup, auth testing without SMTP, tests, PostgreSQL, Playwright, probes, troubleshooting |
| [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) | Render, Docker, PostgreSQL, email, backups, smoke tests, rollback |
| [`docs/PRODUCT.md`](docs/PRODUCT.md) | Unstop/Internshala research and product direction |
| [`docs/INTERVIEW.md`](docs/INTERVIEW.md) | Demo script, engineering decisions, likely questions, code tour |
| [`CHANGELOG.md`](CHANGELOG.md) | Dated change history |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Contribution workflow, testing and documentation expectations, PR and security rules |
| [`AGENTS.md`](AGENTS.md) | Repository maintenance rules and checklists |

## Contributing

Contributions are welcome. Before opening a pull request:

1. Read [`CONTRIBUTING.md`](CONTRIBUTING.md).
2. Run the backend tests (`python -m pytest`) and, when relevant,
   PostgreSQL tests, frontend lint, and frontend build.
3. Update documentation and `CHANGELOG.md` for changes that affect
   features, setup, APIs, tests, deployment, or the live feed.

`CONTRIBUTING.md` contains the full code contribution workflow, testing
expectations, documentation update requirements, pull request
requirements, and security/secret-handling rules.

## License

MIT. See [`LICENSE`](LICENSE).

The legacy `agent.py` and `hackathons.json` are retained in this
repository for history and are not used by the web application.
