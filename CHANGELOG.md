# Changelog

All notable changes to Opportunity Agent are recorded here. The README
and this changelog are updated together for every change.

> **Note (2026-12-25):** Live-feed totals recorded in earlier dated
> entries could not be independently verified and have been removed or
> qualified below. The dated feature and history entries are otherwise
> preserved.

## 2026-12-31 — Restore live service storage

- Fixed the live demo returning `500` for storage routes: the Render
  PostgreSQL instance used by `DATABASE_URL` had expired and been
  removed after its 30-day free-tier period.
- Removed the stale `DATABASE_URL` from the Render web service so the app
  uses its SQLite fallback at `/app/data/opportunity_agent.db`, then
  triggered a fresh deploy. `/api/health` now returns
  `"status": "ok"` and `/api/opportunities` returns the seeded feed.
- Documented Render free PostgreSQL expiry, the one-free-database
  workspace limit, and how to attach a replacement PostgreSQL instance
  for durable accounts/bookmarks in `docs/DEPLOYMENT.md`.

## 2026-12-25 — Documentation refactor

- Reorganized `README.md` around overview, problem statement, features,
  screenshots, architecture, stack, repository structure, prerequisites,
  installation, environment configuration, local running, usage examples,
  API overview, data model, security, testing, deployment, limitations,
  documentation links, contributing, and license.
- Moved detailed documentation into new files:
  - `docs/AUTO_APPLY.md` — auto-apply architecture, supported and blocked
    ATS hosts, configuration, CLI flags, caps, duplicate prevention, logs,
    CAPTCHA and required-question handling, failure handling,
    troubleshooting, security, and responsible use.
  - `docs/API.md` — complete endpoint reference with auth requirements,
    request and response shapes, error codes, rate limits, and examples.
  - `docs/DEVELOPMENT.md` — development setup, authentication testing
    without SMTP, development tokens, local and PostgreSQL testing,
    Playwright browser flows, manual probes, and troubleshooting.
  - `CONTRIBUTING.md` — contribution workflow, testing and documentation
    expectations, pull request requirements, and security/secret rules.
- Removed unverified live-feed counts from `README.md`. The live API
  reported `storage: unavailable` and `/api/opportunities` returned
  `500` during this revision, so the README now states that the live
  feed is updated through scheduled discovery and curated dataset
  imports. Historical live-feed totals in earlier changelog entries were
  also removed or qualified rather than presented as verified counts.
- Corrected PostgreSQL test documentation: the suite has **123 tests** =
  **119 SQLite-compatible tests** + **4 PostgreSQL integration tests**.
  Verified locally: **119 passed, 4 skipped** without
  `TEST_POSTGRES_URL`; **123 passed** with PostgreSQL 16. The
  `scripts/test_postgres.py` script runs only the **4** PostgreSQL
  integration tests, not 3.
- Removed the manually maintained "Last updated" date from `README.md`.
- Removed machine-specific paths and local execution-policy workarounds
  from general installation documentation; Windows-specific workarounds
  are documented only in `docs/DEVELOPMENT.md` troubleshooting.
- Documented Docker as configured in the repository but not independently
  verified in the current environment; removed machine-specific wording.
- Made `scripts/test_postgres.py` portable: the default `pgserver` data
  directory is now `opportunity-agent-pgdata` under the system temporary
  directory, with `PGSERVER_DATA` as an override. Verified: 4 passed.
- Verified both Playwright browser flows locally against disposable
  SQLite databases: `scripts/e2e_bookmarks.py` and `scripts/e2e_auth.py`
  passed.
- Verified the single-origin production path locally: the built frontend
  served by FastAPI with `SERVE_FRONTEND=1` returned the React HTML at
  `/`, healthy `/api/health`, and working `/api/opportunities`.
- Re-ran the SQLite suite in the final state: 119 passed, 4 skipped.
- Preserved the legacy project history in the [Project history](#project-history)
  section below and retained `agent.py` and `hackathons.json`.
- No application logic, API behavior, database schema, or frontend
  functionality was changed.

## 2026-11-23 — Autonomous auto-apply

- Added an **autonomous auto-apply engine** (`autoapply.py`,
  `autoapply_browser.py`, `auto_apply.py`). It plans which saved
  opportunities to submit, fills each ATS form from the profile, uploads
  the resume, answers known screening questions, and submits **without
  manual approval**.
- Auto-apply only submits through official ATS career pages
  (Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee,
  Jobvite, Breezy). LinkedIn, Indeed, Unstop, Internshala, and other
  boards that ban automation are refused and reported as `skipped`.
- Added `autoapply.json` configuration (gitignored) with types,
  `min_score`, `daily_cap`, `max_per_run`, resume path, and explicit
  screening answers. See `autoapply.json.example`.
- Added the `auto_apply.py` CLI: `--plan`, `--dry-run`, `--force`,
  `--limit`, `--min-score`, `--types`, `--headful`, `--json`.
- Added the `auto_apply_runs` table (schema version 6) logging every
  attempt (`submitted`, `filled`, `needs_review`, `failed`, `skipped`),
  plus a `submitted_today` daily cap and `applied_urls` de-duplication.
  Successful submissions also mark the tracker as `applied`.
- Honest behaviour: a CAPTCHA, an unknown required question, or a
  missing confirmation screen stops the submission and reports
  `needs_review` instead of guessing.
- Added **21 auto-apply unit tests** (classification, plan, settings,
  answer synthesis, run log). Suite: **119 passed, 4 skipped**.

## 2026-11-21

- Added a **location filter** (for example `India`, `Bengaluru`, `Remote`)
  to the advanced filter panel.
- Imported structured open-source internship datasets, filtered for
  India/remote. Dated live-feed and scan totals originally recorded here
  were not independently verified and were removed on 2026-12-25.
- Added the **Apply flow**: saved contact details, one-click copy of an
  application kit, opens the official application page, and marks the
  opportunity as applied.
- Added profile contact fields: phone, college, graduation year, GitHub,
  LinkedIn, and portfolio.
- Added a **⤓ Sync curated internships** dashboard action.
- Added **application tracker** with Interested / Applied / Interview /
  Offer / Rejected stages and private notes.
- Added **skill match / skill gaps**, **similar opportunities**, and a
  **closing within 7 days** radar.
- Added a **keep-alive** GitHub Actions workflow to reduce Render cold
  starts.
- Fixed the scheduled discovery workflow so it skips cleanly without
  secrets, and configured the Gemini/Tavily action secrets.

## 2026-11-23

### Fixed
- Application notes now load back into the detail drawer instead of
  disappearing after a refresh.
- Apply is disabled when a listing has no application URL, and the app no
  longer marks it applied in that case.
- The mobile layout now has a collapsible sidebar with an overlay instead
  of a fixed 246px sidebar on small screens.
- Scheduled discovery now rebases before pushing the snapshot, avoiding
  non-fast-forward failures.

### Added
- **Load more** pagination (24 cards at a time) for large result sets.
- **Profile-strength panel** with a completeness score and suggestions.
- **Applications status filter** (All / Interested / Applied / Interview /
  Offer / Rejected).
- Curated dataset cache (`CURATED_CACHE_HOURS`, default 24) so sync does
  not re-download 15 MB every time; stale cache is used if the network
  fails.

## 2026-11-22

- Updated the live profile for a 2028 graduate: graduation year `2028`,
  16 interests, and 8 preferred locations (India + remote cities).
- Curated import now filters for **undergraduate (Bachelor's) eligibility**
  and prioritizes **Summer 2027** internships, the correct cycle for a
  3rd-year / 5th-semester student graduating in 2028. Master's/PhD/MBA-only
  roles are excluded.
- Re-imported the live curated set after applying the undergraduate and
  Summer 2027 filters. Dated record totals originally recorded here were
  not independently verified and were removed on 2026-12-25.
- Confirmed no `Summer2028` open-source datasets exist yet, so the
  curated import stays on the 2027 sources.
- Simplified **Apply**: clicking Apply directly opens the official
  application page and marks the opportunity as applied. The intermediate
  save-details panel was removed.

## 2026-11-21

### Changed (same day)
- Recommendation scoring now expands synonyms such as `AI/ML` →
  artificial intelligence / machine learning, matches skills against the
  listing text when a source omits required skills, and treats
  `India`/`Remote` preferences more accurately. This raises realistic
  match scores for AI, software, and forward-deployed engineering roles.

## 2026-11-15

- Added the **application tracker** (Interested / Applied / Interview /
  Offer / Rejected) with private notes and an Applications view.
- Added advanced filters: work mode, deadline window, stipend/prize
  listed, and matches-my-skills.
- Added a **closing within 7 days** radar.
- Added **skill match / skill gaps**, **similar opportunities**, and
  **share link** to the detail drawer.
- Added a keep-alive workflow and made scheduled discovery skip cleanly
  when secrets are missing.
- Discovery became profile-aware and can process up to 10 Gemini
  extractions per run.

## 2026-11-14

- Deployed publicly on Render with PostgreSQL.
- Added advanced filters, sorting, bookmark counts, and the details
  drawer.
- Added resume/CV onboarding (PDF, DOCX, TXT) with Gemini extraction.
- Added automatic first-run internship/job discovery.
- Added optional email verification, password reset, account lockout,
  revocable sessions, and database-backed rate limits.
- Added a PostgreSQL adapter and integration tests beside SQLite.
- Added candidate history so repeated discovery runs keep finding new
  listings.
- Added deployment docs, architecture docs, an interview guide, and
  product research notes.

## 2026-11-13

- Added evidence-based Gemini extraction (verbatim evidence and deadline
  evidence), on-demand link verification, and SSRF protection.
- Added the React dashboard, bookmarks, profile editor, search, filters,
  sorting, and the opportunity detail drawer.
- Renamed and expanded the original drone-hackathon scout into
  Opportunity Agent.

## 2026-11-10

- Added SQLite persistence with automatic JSON migration.
- Added on-demand link verification with SSRF protection.
- Added evidence snippets and deadline-evidence rules.
- Added the React details drawer and saved-opportunity flows.
- Added the email digest and generalized GitHub Actions discovery.

## Project history

Opportunity Agent began as an earlier drone-hackathon scout. Its search,
AI filtering, link checking, email digest, and GitHub Actions ideas were
preserved and generalized into the current platform. The original
`agent.py` and its empty `hackathons.json` data file remain in the
repository for history and are not used by the web application.
