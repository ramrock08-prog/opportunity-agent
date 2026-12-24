# Opportunity Agent

[![CI](https://github.com/ramrock08-prog/opportunity-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/ramrock08-prog/opportunity-agent/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**An AI-powered opportunity discovery platform for students.**

Repository: <https://github.com/ramrock08-prog/opportunity-agent>  
Live demo: <https://opportunity-agent-v39s.onrender.com>  
CI: [all backend, frontend, and PostgreSQL jobs passing](https://github.com/ramrock08-prog/opportunity-agent/actions)  
Last updated: **23 November 2026**

Opportunity Agent searches the web for internships, hackathons, jobs,
scholarships, fellowships, competitions, and research programs; extracts
structured records with Gemini; validates them; stores them in SQLite
or PostgreSQL; and ranks them against a student profile in a React
dashboard.

An optional **autonomous auto-apply engine** can then fill and submit
applications through official ATS career pages without per-application
approval, while refusing job boards that forbid automation.

This project grew out of an earlier drone-hackathon scout. Its search,
AI filtering, link checking, email digest, and GitHub Actions ideas are
preserved and generalized in Opportunity Agent.

![Opportunity Agent dashboard](docs/screenshots/dashboard.png)

<details>
<summary>Opportunity detail drawer</summary>

![Opportunity detail drawer](docs/screenshots/opportunity-detail.png)

</details>

> **Data-quality principle:** this app does not claim an opportunity is
> "verified open". Link checks prove only that a page responded. Deadline,
> eligibility, and open/closed status must be confirmed on the official
> page.

---

## Features

### Discovery and AI
- Profile-aware Tavily search across seven opportunity categories.
- Deep internship/job search with official-career queries, directory
  filtering, and up to 10 Gemini extractions per run.
- Candidate history so repeated searches keep finding new listings.
- Curated datasets are cached for 24 hours (`CURATED_CACHE_HOURS`) to
  avoid re-downloading 15 MB on every sync.
- Gemini structured extraction with strict anti-hallucination rules.
- Verbatim evidence snippets stored with each record.
- Deadlines are only accepted when the source supports them.
- Rule-based validation (URLs, category, confidence, date format, past deadlines).
- URL and title/organization deduplication.
- Optional on-demand link verification with honest status reporting.
- SSRF protection: verification only fetches stored URLs on public hosts.

### Web application
- Responsive React dashboard with dark sidebar.
- Search, category filters, and advanced work-mode / deadline / skills /
  location filters.
- Personalized "For you" ranking with transparent reasons, synonym-aware
  interest matching, and skill matching even when a source omits the
  required-skills list.
- Save/unsave opportunities with persistent per-user bookmarks.
- Application tracker with interested/applied/interview/offer/rejected
  stages and private notes.
- Saved opportunities and Applications views with live counts.
- Closing-within-7-days radar and deadline-aware sorting.
- Skill-match and skill-gap comparison against the profile.
- Similar-opportunity suggestions and shareable links.
- One-click **Apply** button that opens the official application page and
  marks the opportunity as applied in the tracker.
- **Curated internship import** from open-source listing datasets
  (17,000+ listings) filtered for India/remote, undergraduate
  (Bachelor's) eligibility, and profile relevance, with Summer 2027
  internships prioritized for 3rd-year students graduating in 2028.
- Opportunity detail drawer with eligibility, skills, stipend, evidence,
  source/application links, and a manual link check.
- First-run profile onboarding for new accounts.
- Resume/CV upload (PDF, DOCX, TXT) auto-fills the profile with Gemini,
  available from first-run onboarding and an always-visible Import resume
  button.
- Automatic internship/job discovery after the first profile save.
- Profile editor for degree, branch, year, skills, interests, locations,
  remote preference, and categories.
- **Load more** pagination so large result sets stay fast.
- **Mobile navigation** with a collapsible sidebar.
- **Profile-strength panel** with a completeness score and suggestions.
- Application **status filter** and persistent application notes.
- Loading, empty, error, and backend-offline states.
- "Explore opportunities" smoothly scrolls to the results workspace.

### Autonomous applications
- **Autonomous auto-apply engine** that fills and submits ATS
  applications unattended — no per-application approval.
- Submits only through official ATS career pages: Greenhouse, Lever,
  Ashby, Workable, SmartRecruiters, Recruitee, Jobvite, and Breezy.
- Refuses boards that forbid automation (LinkedIn, Indeed, Unstop,
  Internshala, and more) and reports them as `skipped` with a reason.
- `--plan` shows exactly what would be submitted, without a browser.
- `--dry-run` fills every form but stops before submit.
- Profile-driven answers: name, contact, links, college, degree, and a
  map of explicit screening answers in `autoapply.json`.
- Per-run (`max_per_run`) and daily (`daily_cap`) caps, plus
  already-applied de-duplication.
- Every attempt is logged with an honest outcome: `submitted`, `filled`,
  `needs_review`, `failed`, or `skipped`. CAPTCHAs and unknown required
  questions stop the submission instead of guessing.
- A confirmed submission marks the application tracker as `applied`.

### Accounts and security
- Optional JWT authentication (`AUTH_REQUIRED=1`).
- PBKDF2-SHA256 password hashing with per-password salt.
- Email verification with single-use, expiring tokens.
- Password reset with session revocation.
- Account lockout after repeated failed sign-ins.
- Revocable server-side sessions (logout works immediately).
- Database-backed rate limits on registration, login, reset,
  verification, discovery, and link checks.
- Strict per-user profiles, bookmarks, and recommendations.
- Demo workspace when authentication is disabled.
- Secrets stay server-side; the frontend never receives API keys.

### Operations
- SQLite for a single instance or PostgreSQL via `DATABASE_URL`.
- Automatic legacy JSON import and schema migrations.
- Transactional writes and a **cross-process** database discovery lock.
- HTML email digest (`notify.py --preview` / `--send`).
- Verification and reset emails through Gmail SMTP.
- GitHub Actions scheduled discovery with JSON snapshot persistence.
- Docker multi-stage build; Render blueprint included.
- 119 SQLite tests + 4 PostgreSQL integration tests, plus two Playwright
  browser flows.

---

## Architecture

```text
                    GitHub Actions (schedule)
                               |
                               v
   Tavily Search  ->  Gemini extraction  ->  validator  ->  deduplicator
                               |                              |
                               |                              v
                     evidence + deadline checks          SQLite
                                                             |
                                                             v
 React dashboard  <----------  FastAPI REST API  <------  services
       |                              |
       |                              +--> JWT auth (optional)
       |                              +--> on-demand link verification
       +--> save / search / filter / detail drawer / profile editor
```

**Backend stack:** Python 3.10+, FastAPI, Pydantic, SQLite/PostgreSQL,
psycopg, google-genai, Tavily, PyJWT, requests.

**Frontend stack:** React 19, Vite 8, JavaScript, CSS, ESLint.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for request flows,
schema, and trust boundaries, and [`docs/PRODUCT.md`](docs/PRODUCT.md)
for the Unstop/Internshala product research and our original feature set.

---

## Quick start (Windows PowerShell)

### 1. Backend

```powershell
cd F:\opportunity-agent

# Activate or create the virtual environment
.\.venv\Scripts\Activate.ps1

# Install dependencies
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Create local configuration (never commit .env)
Copy-Item .env.example .env
notepad .env   # add GEMINI_API_KEY and TAVILY_API_KEY

# Run the API
.\.venv\Scripts\python.exe -m uvicorn api:app --reload
```

- API: <http://127.0.0.1:8000>
- Interactive docs: <http://127.0.0.1:8000/docs>
- Health: <http://127.0.0.1:8000/api/health>

### 2. Frontend

In a second terminal:

```powershell
cd F:\opportunity-agent\frontend
& F:\Tools\nodejs\npm.cmd install
& F:\Tools\nodejs\npm.cmd run dev
```

Open <http://localhost:5173>. Vite proxies `/api` to FastAPI, so no CORS
setup is needed for local development.

> On this machine, use `npm.cmd` instead of `npm` because the PowerShell
> script wrapper is blocked by execution policy.

### 3. Production build

```powershell
cd F:\opportunity-agent\frontend
& F:\Tools\nodejs\npm.cmd run build
```

FastAPI serves `frontend/dist` at `/` when `SERVE_FRONTEND=1`:

```powershell
$env:SERVE_FRONTEND = "1"
.\.venv\Scripts\python.exe -m uvicorn api:app --host 0.0.0.0 --port 8000
```

### 4. Autonomous applications (optional)

Auto-apply is an operator tool that runs on this machine; the public web
service never launches a browser.

```powershell
cd F:\opportunity-agent

# Configure it (never commit autoapply.json)
Copy-Item autoapply.json.example autoapply.json
notepad autoapply.json   # set resume_path and your screening answers

# Install the browser driver
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\playwright.exe install

# Preview what would be submitted, then fill without submitting
.\.venv\Scripts\python.exe .\auto_apply.py --plan
.\.venv\Scripts\python.exe .\auto_apply.py --dry-run

# Autonomous submission (requires "enabled": true, or --force)
.\.venv\Scripts\python.exe .\auto_apply.py --force --limit 5
```

> Defaults to the locally installed Microsoft Edge
> (`browser_channel: "msedge"`), so `playwright install` is only needed
> if you prefer bundled Chromium. Set `"headless": false` (or pass
> `--headful`) to watch it work.

---

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `GEMINI_API_KEY` | Gemini extraction | required for discovery |
| `GEMINI_MODEL` | Gemini model ID | `gemini-3.5-flash-lite` |
| `TAVILY_API_KEY` | Web search | required for discovery |
| `OPPORTUNITY_DB_PATH` | SQLite file | `data/opportunity_agent.db` |
| `DATABASE_URL` | PostgreSQL URL; overrides SQLite | empty |
| `CORS_ORIGINS` | Comma-separated allowed origins | localhost:5173 |
| `SERVE_FRONTEND` | Serve React build from FastAPI | `0` |
| `PUBLIC_APP_URL` | Base URL used in account emails | `http://localhost:5173` |
| `AUTH_REQUIRED` | Require sign-in for user data | `0` |
| `AUTH_REQUIRE_VERIFIED` | Require verified email | `1` |
| `AUTH_DEV_SHOW_TOKENS` | Expose dev verification/reset tokens | `0` |
| `AUTH_SECRET` | JWT signing secret | dev fallback |
| `AUTH_TOKEN_MINUTES` | Session lifetime | `10080` (7 days) |
| `CURATED_CACHE_HOURS` | Curated dataset cache lifetime | `24` |
| `RATE_LIMIT_ENABLED` | Database-backed abuse protection | `1` |
| `TRUST_PROXY` | Trust `X-Forwarded-For` behind a proxy | `0` |
| `SENDER_EMAIL` | Account/digest sender | optional |
| `SENDER_PASSWORD` | Gmail app password | optional |
| `RECEIVER_EMAIL` | Digest recipient | optional |

Generate a production secret:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

The configured Gemini model was verified against the API key with
`client.models.list()`; no generation credits were used.

### Testing verified accounts without SMTP

For local authentication testing, use a development token flow:

```powershell
$env:AUTH_REQUIRED = "1"
$env:AUTH_REQUIRE_VERIFIED = "1"
$env:AUTH_DEV_SHOW_TOKENS = "1"
$env:AUTH_SECRET = "local-development-secret"
.\.venv\Scripts\python.exe -m uvicorn api:app --reload
```

With SMTP unset, the registration screen shows a **Verify now
(development)** button. Never enable `AUTH_DEV_SHOW_TOKENS` on a public
deployment; configure Gmail SMTP instead.

---

## Discovery commands

```powershell
# One category, three Gemini extractions max
.\.venv\Scripts\python.exe .\run_agent.py --category internship --limit 3

# Revalidate stored records and export a JSON backup
.\.venv\Scripts\python.exe .\clean_saved.py

# Rank current opportunities in the terminal
.\.venv\Scripts\python.exe .\recommend.py

# Preview the email digest without sending
.\.venv\Scripts\python.exe .\notify.py --preview

# Send the digest (requires Gmail variables)
.\.venv\Scripts\python.exe .\notify.py --send
```

`run_agent.py` revalidates existing records before saving, so expired or
malformed rows do not silently accumulate.

---

## Auto-apply commands

```powershell
# Show the plan (no browser)
.\.venv\Scripts\python.exe .\auto_apply.py --plan

# Fill every form but never submit
.\.venv\Scripts\python.exe .\auto_apply.py --dry-run

# Run autonomously; caps and de-duplication are enforced
.\.venv\Scripts\python.exe .\auto_apply.py --force --limit 5

# Narrow the run
.\.venv\Scripts\python.exe .\auto_apply.py --force `
  --types internship,job --min-score 60 --limit 10

# Watch the browser and print a JSON summary
.\.venv\Scripts\python.exe .\auto_apply.py --headful --json
```

`--force` runs even when `autoapply.json` has `"enabled": false`; a
normal autonomous run just needs `enabled: true`. Each run writes
`autoapply_report.json` (gitignored) and rows in `auto_apply_runs`.
Configure behaviour in `autoapply.json` (see `autoapply.json.example`).

---

## API overview

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| GET | `/` | – | API info or production React app |
| GET | `/api` | – | API info |
| GET | `/api/health` | – | Status, storage, auth mode |
| GET | `/api/auth/status` | - | Sign-in/verification requirements |
| POST | `/api/auth/register` | - | Create account or start verification |
| POST | `/api/auth/login` | - | Exchange credentials for a session |
| POST | `/api/auth/verify-email` | - | Consume verification token |
| POST | `/api/auth/resend-verification` | - | Resend verification email |
| POST | `/api/auth/forgot-password` | - | Send a reset link |
| POST | `/api/auth/reset-password` | - | Set a new password |
| POST | `/api/auth/logout` | Bearer | Revoke current session |
| GET | `/api/auth/me` | Bearer | Current user |
| GET | `/api/opportunities` | - | Validated opportunities |
| POST | `/api/opportunities/verify` | User | Check stored links on demand |
| GET | `/api/recommendations` | User | Ranked for current profile |
| GET | `/api/profile` | User | Current profile |
| PUT | `/api/profile` | User | Update current profile |
| POST | `/api/profile/import-resume` | User | Parse PDF/DOCX/TXT into a profile |
| POST | `/api/discover` | User | Run limited web discovery |
| POST | `/api/discover/curated` | User | Import structured internship datasets |
| GET | `/api/bookmarks` | User | Current user's bookmarks |
| POST | `/api/bookmarks` | User | Save a bookmark |
| DELETE | `/api/bookmarks?url=...` | User | Remove a bookmark |
| GET | `/api/applications` | User | Application tracker rows and counts |
| PUT | `/api/applications` | User | Set status/note for an opportunity |
| DELETE | `/api/applications?url=...` | User | Stop tracking an opportunity |

"User" means the demo user when `AUTH_REQUIRED=0`, or a valid bearer token
when authentication is enabled.

---

## Testing

```powershell
# Backend unit, database, auth, API, validation, scoring, digest,
# and auto-apply tests
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

Current result: **119 passed, 4 skipped** with SQLite (PostgreSQL tests
are skipped unless a database is configured). With the local PostgreSQL
server enabled: **123 passed**.

```powershell
# Starts a temporary PostgreSQL server with pgserver and runs the 3
# PostgreSQL integration tests against it.
.\.venv\Scripts\python.exe .\scripts\test_postgres.py
```

### Browser tests

`scripts/e2e_bookmarks.py` verifies save → refresh → saved-view → remove →
details drawer → mocked link check. Requires:
- FastAPI on `127.0.0.1:8000`
- Vite on `127.0.0.1:5173`
- Microsoft Edge installed (Playwright uses `channel="msedge"`)

```powershell
.\.venv\Scripts\python.exe .\scripts\e2e_bookmarks.py
```

`scripts/e2e_auth.py` verifies registration → required email
verification → profile save → logout → password reset → login →
restored profile. It requires an auth-enabled backend on port `8001`
with `AUTH_REQUIRE_VERIFIED=1` and `AUTH_DEV_SHOW_TOKENS=1`, plus a Vite
server on port `5174` with `VITE_API_BASE=http://127.0.0.1:8001`. See
the script docstring.

Credit-consuming integration probes are deliberately isolated in
`scripts/manual/` so `pytest` never spends Tavily or Gemini credits.

---

## Docker

> Docker is not installed on this development machine, so the image
> recipe has not been executed here. The equivalent production path was
> verified locally by building `frontend/dist` and serving it from
> FastAPI with `SERVE_FRONTEND=1`.

```powershell
# Build the frontend and backend into one image
docker build -t opportunity-agent .

# Run with your local secrets
docker run --rm -p 8000:8000 --env-file .env `
  -e SERVE_FRONTEND=1 -e AUTH_REQUIRED=1 `
  -v opportunity_data:/app/data opportunity-agent
```

Or:

```powershell
docker compose up --build
```

SQLite needs a persistent volume at `/app/data`. The included
`render.yaml` describes a Render deployment; update `CORS_ORIGINS` to
your real URL. Full instructions: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

---

## Project structure

```text
opportunity-agent/
├── api.py                  FastAPI app, auth dependencies, routes
├── auth.py                 PBKDF2 hashing + JWT helpers
├── database.py             SQLite schema, migrations, legacy import
├── storage.py              Opportunity repository + JSON export
├── bookmarks.py            Per-user bookmark repository
├── profile.py              Per-user profile model + repository
├── opportunity.py          Opportunity dataclass
├── search.py               Tavily queries and search
├── ai.py                   Gemini extraction + resume profile parsing
resume.py               PDF/DOCX/TXT resume text extraction
├── validator.py            Rule-based data validation
├── dedup.py                URL/title deduplication
├── verification.py         Honest on-demand link checks (SSRF-aware)
├── scorer.py               Transparent 0–100 relevance score
├── text_utils.py           Whitespace/encoding hygiene
├── run_agent.py            Discovery pipeline CLI
├── notify.py               HTML email digest
├── autoapply.py            Auto-apply planning, settings, run log
├── autoapply_browser.py    Playwright driver + ATS adapters
├── auto_apply.py           Auto-apply CLI
├── autoapply.json.example  Auto-apply configuration template
├── agent.py                Legacy original drone scout (kept for history)
├── tests/                  119 SQLite tests + 4 PostgreSQL tests
├── scripts/
│   ├── e2e_bookmarks.py    Playwright bookmark/details flow
│   ├── e2e_auth.py         Playwright auth flow
│   └── manual/             Credit-consuming integration probes
├── frontend/
│   ├── src/App.jsx          Dashboard shell and data loading
│   ├── src/AuthScreen.jsx   Sign-in / registration
│   ├── src/OpportunityCard.jsx
│   ├── src/OpportunityDetail.jsx
│   ├── src/ProfileEditor.jsx
│   └── vite.config.js       Dev proxy to FastAPI
├── docs/
├── Dockerfile
├── docker-compose.yml
├── render.yaml
├── requirements.txt
└── requirements-dev.txt
```

`data/opportunity_agent.db` is created at runtime and ignored by Git.
`bookmarks.json` and `profile.json` are legacy/private local files and are
also ignored.

---

## Data model

`Opportunity` fields: title, type, organization, description, source and
application URLs, deadline, start date, location, remote flag, eligibility,
required skills, fields, degree/year requirements, stipend, prize money,
source host, confidence, verbatim evidence, and deadline evidence.

Relevance scoring is deliberately transparent:

| Component | Maximum points |
|---|---|
| Selected opportunity type | 20 |
| Interest matches | 35 |
| Skill matches | 20 |
| Location match | 15 |
| Remote preference | 10 |
| Extraction confidence | 10 |

The final score is normalized to 0–100. It is a **relevance estimate**,
not an eligibility decision.

---

## Security notes

Implemented:
- `.env`, local profile, bookmarks, auto-apply settings/reports, and
  database files are gitignored.
- Auto-apply stores no credentials, never solves a CAPTCHA, and refuses
  hosts that forbid automation; it runs locally, not in the public web
  service.
- Password hashing uses PBKDF2-SHA256 with random salts.
- JWT sessions are signed, expiring, and revocable server-side.
- Email verification and password reset use single-use, expiring,
  hashed tokens.
- Failed sign-ins trigger a 15-minute account lockout.
- Database-backed rate limits cover registration, login, verification,
  password reset, discovery, and link checks.
- Per-user queries prevent cross-account profile/bookmark access.
- API keys never reach the browser; auth tokens are sent as headers.
- CORS uses an explicit allow-list.
- Link verification rejects private/loopback hosts and re-checks every
  redirect to reduce SSRF risk.
- Frontend HTML escapes untrusted opportunity text via React; email HTML
  is explicitly escaped.
- PostgreSQL is supported through the same tested repository layer.

Remaining limitations:
- No MFA/WebAuthn and no admin console.
- Fixed-window rate limiting is database-backed but not a distributed
  Redis limiter; it is adequate for this project's scale.
- Gmail SMTP deliverability depends on the account's app-password setup.
- No account email-change flow or data-export/delete workflow.
- SQLite still serializes writes; use PostgreSQL for higher concurrency.
- Docker has not been built on this Windows machine (Docker absent).
- A public deployment still requires your Render account and secrets.

These are documented intentionally rather than hidden.

---

## Live deployment

- **URL:** <https://opportunity-agent-v39s.onrender.com>
- **Host:** Render Docker web service (free instance)
- **Database:** Render PostgreSQL (free instance, Oregon)
- **CI:** GitHub Actions (backend tests, frontend lint/build, PostgreSQL tests)
- **Current feed:** 168 internships, 3 jobs, 1 scholarship, 1 fellowship
  (198 total)

The public demo intentionally runs with `AUTH_REQUIRE_VERIFIED=0` so
visitors can create an account without needing an SMTP mailbox. Email
verification is fully implemented and tested; to enforce it, add
`SENDER_EMAIL` and `SENDER_PASSWORD` (Gmail app password) in Render,
set `AUTH_REQUIRE_VERIFIED=1`, and redeploy. Do not enable
`AUTH_DEV_SHOW_TOKENS` publicly.

The free Render web instance sleeps after inactivity; a GitHub Actions
keep-alive workflow pings `/api/health` every 10 minutes so the site
normally opens immediately. The free PostgreSQL instance is managed by
Render and may have its own retention policy.

---

## Roadmap status

- **Phase A — Core frontend:** complete (details, saved count, filters,
  sorting, profile, search, states).
- **Phase B - Backend architecture:** SQLite and PostgreSQL supported;
  JSON storage replaced with automatic migrations.
- **Phase C — AI quality:** evidence snippets, deadline-evidence rules,
  on-demand link verification, deduplication, confidence scoring.
- **Phase D — Original functionality:** email digest and scheduled GitHub
  Actions restored on the generalized pipeline.
- **Phase E - Accounts:** JWT auth, verification, reset, lockout,
  revocable sessions, rate limits, and per-user isolation.
- **Phase F - Deployment:** deployed on Render with PostgreSQL, Docker
  packaging, CI, and documentation. Email verification is one environment
  variable away once SMTP credentials are added.
- **Phase G — Interview readiness:** see
  [`docs/INTERVIEW.md`](docs/INTERVIEW.md) for a demo script, likely
  questions, and a code tour.
- **Phase H — Autonomous apply:** a Playwright auto-apply engine with
  per-run and daily caps, a run log, and honest refusals on boards that
  forbid automation.

---

## Honest limitations

- Search snippets can be incomplete; extraction may miss facts.
- A reachable URL does not prove a role is open.
- Eligibility and deadlines are only as reliable as the source snippet.
- Discovery quality depends on Tavily ranking and Gemini extraction.
- The app intentionally keeps records with unknown deadlines rather than
  inventing one (validation rejects only dates that are malformed or past).
- Existing stored records may contain older encoding artifacts; new
  records are cleaned automatically.
- Auto-apply submits only on supported ATS career pages. Job boards that
  forbid automation are refused, so coverage depends on where a listing
  is hosted.
- Auto-apply cannot solve CAPTCHAs or assessments; those applications
  stop at `needs_review`.
- ATS forms change over time; a changed form degrades to
  `needs_review` rather than submitting incomplete answers.
- Auto-apply answers come only from your profile and the answers you
  write in `autoapply.json`. It never invents an answer.

Always verify on the official page before applying.

---

## Documentation maintenance rule

This README is part of the definition of done. Every change that affects
features, setup, APIs, tests, deployment, or the live feed **must** update:

1. `README.md` (features, commands, counts, limitations)
2. `CHANGELOG.md` (what changed and when)
3. `docs/ARCHITECTURE.md` and `docs/PRODUCT.md` when behavior changes

See [`AGENTS.md`](AGENTS.md) for the short checklist. The goal is that the
README always describes the current project, not an older version.

---

## Changelog

See [`CHANGELOG.md`](CHANGELOG.md). Recent highlights:

- **21 Nov 2026** — curated internship import (17,000+ listings), one-click
  Apply panel with saved contact details, location filter, application
  tracker, skill match/gaps, similar opportunities, keep-alive workflow.
- **15 Nov 2026** — deep profile-aware discovery, resume onboarding,
  advanced filters, closing-deadline radar.
- **14 Nov 2026** — public Render deployment with PostgreSQL, JWT accounts,
  email verification/reset, rate limits, and CI.

---

## License

MIT. See [`LICENSE`](LICENSE). The legacy `agent.py` is retained in this
repository for history and is not used by the web application.
