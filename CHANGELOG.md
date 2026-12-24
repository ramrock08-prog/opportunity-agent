# Changelog

All notable changes to Opportunity Agent are recorded here. The README
and this changelog are updated together for every change.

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
- Imported structured open-source internship datasets:
  **17,000+ listings scanned**, filtered for India/remote, producing
  **193 internships** live (198 records total).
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
- Re-imported the live curated set: **173 records** (168 internships,
  3 jobs, 1 scholarship, 1 fellowship).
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
