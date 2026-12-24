# Contributing to Opportunity Agent

Thank you for considering a contribution. This project is a production-style
student opportunity platform, so changes should keep the code, tests,
documentation, and deployment configuration consistent.

## Code contribution workflow

1. **Open an issue or discuss first** for significant behavior changes,
   schema changes, new API routes, or dependency upgrades.
2. **Fork the repository** and create a focused branch from `main`.
3. **Set up the development environment** using
   [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md).
4. **Make the smallest coherent change** that solves the problem. Keep
   unrelated refactors out of the same pull request.
5. **Add or update tests** for behavior changes, bug fixes, and new edge
   cases.
6. **Run the relevant checks** locally (see [Testing expectations](#testing-expectations)).
7. **Update documentation and `CHANGELOG.md`** when the change affects
   features, setup, APIs, tests, deployment, or the live feed.
8. **Commit with a clear message** and open a pull request against `main`.

Do not commit generated databases, local configuration, reports, or logs.

## Testing expectations

Run the backend suite from the repository root:

```bash
python -m pytest
```

Expected baseline in the current repository state:

- **119 passed, 4 skipped** without `TEST_POSTGRES_URL` (the 4 skipped are
  PostgreSQL integration tests).
- **123 passed** when `TEST_POSTGRES_URL` points at PostgreSQL 16.
- `python scripts/test_postgres.py` runs the **4 PostgreSQL integration
  tests** against a temporary `pgserver` instance. This is a subset of the
  full suite, not a separate total.

When your change touches database portability, storage, auth sessions, or
PostgreSQL-specific SQL, run the PostgreSQL integration tests as well:

```bash
python scripts/test_postgres.py
```

Frontend changes require:

```bash
cd frontend
npm run lint
npm run build
```

Optional checks:

```bash
python -m ruff check .
python -m compileall -q . -x "\.venv|node_modules|__pycache__"
```

Additional expectations:

- **Bug fixes:** add a regression test that fails before the fix.
- **New API behavior:** add API tests for success and error paths.
- **Discovery/validation/scoring changes:** add unit tests for the rule or
  scoring component you changed.
- **Auto-apply changes:** keep planning and run-log logic testable without
  Playwright; browser-dependent behavior belongs in
  `autoapply_browser.py`.
- **Browser flows:** `scripts/e2e_bookmarks.py` and `scripts/e2e_auth.py`
  require running servers and Microsoft Edge. Run them when your change
  affects the covered flows, and report whether they were executed.
- **Credit-consuming probes:** keep live Tavily/Gemini probes in
  `scripts/manual/`; do not add them to `pytest`.
- **Test counts in documentation:** update test counts only after running
  the suite, and keep the 119 SQLite-compatible + 4 PostgreSQL-specific =
  123 total structure consistent everywhere.

CI (`.github/workflows/tests.yml`) must pass. It runs three jobs:

1. Backend tests on SQLite.
2. PostgreSQL integration tests against a `postgres:16` service.
3. Frontend `npm ci`, lint, and build.

## Documentation update expectations

Documentation is part of the definition of done. A change is not complete
until the relevant documents are updated.

### Definition of done

1. **`README.md`** is updated when the change affects:
   - features or user-facing behavior
   - setup or run commands
   - API endpoints
   - environment variables
   - test counts
   - deployment or the live feed
   - known limitations
2. **`CHANGELOG.md`** is updated with a dated bullet.
3. **`docs/ARCHITECTURE.md`** is updated when data flow, schema, auth,
   discovery, auto-apply architecture, or infrastructure changes.
4. **`docs/API.md`** is updated when routes, request bodies, responses,
   error codes, auth requirements, or rate limits change.
5. **`docs/AUTO_APPLY.md`** is updated when auto-apply settings, CLI
   flags, ATS classification, safeguards, or outcomes change.
6. **`docs/DEVELOPMENT.md`** is updated when setup, testing, development
   tokens, browser flows, probes, or troubleshooting change.
7. **`docs/DEPLOYMENT.md`** is updated when Render, Docker, PostgreSQL,
   environment variables, email, backups, or production procedures change.
8. **`docs/PRODUCT.md`** is updated when product features or the
   Unstop/Internshala comparison change.
9. **`docs/INTERVIEW.md`** is updated when the story, verified metrics, or
   code tour changes.
10. **`AGENTS.md`** is updated when maintenance rules or checklists change.

### README checklist

- [ ] Feature list matches what the app actually does.
- [ ] Commands work and are portable (no machine-specific paths or local
      execution-policy workarounds in general installation steps).
- [ ] Test counts match verified `pytest` runs: 119 passed, 4 skipped
      without `TEST_POSTGRES_URL`; 123 passed with it; the PostgreSQL
      script runs 4 tests.
- [ ] Live URL and deployment description are accurate.
- [ ] No hardcoded live-feed counts are published unless they were
      verified against the live database or API. Prefer a neutral
      statement such as: "The live feed is updated through scheduled
      discovery and curated dataset imports."
- [ ] Limitations are honest and current.
- [ ] Relative Markdown links resolve to existing files, and referenced
      images exist.
- [ ] `README.md` has no manually maintained "Last updated" date; use Git
      history for revision tracking.

### Documentation style

- Use relative Markdown links between repository documents.
- Keep security warnings intact, especially the rule that
  `AUTH_DEV_SHOW_TOKENS` must never be enabled on a public deployment.
- Do not claim a command, Docker build, browser flow, deployment, or test
  result was verified unless it was actually executed.
- Do not invent features, endpoints, request fields, test results,
  performance numbers, or deployment status.
- Avoid duplicating detailed reference material across documents. Keep
  the README as an overview and link to `docs/` for deep details.
- Keep historical entries in `CHANGELOG.md`; add new dated entries rather
  than rewriting history.
- Use valid fenced code blocks and keep tables well-formed.

## Pull request requirements

A pull request should include:

- A clear description of the problem and the change.
- The linked issue, when one exists.
- The tests or checks you ran and their results.
- Screenshots or a short recording for visible UI changes.
- Updated documentation and a `CHANGELOG.md` entry when relevant.
- Confirmation that no secrets, local configuration, or user data are
  included.
- A focused diff with no unrelated formatting churn.

Before requesting review:

- [ ] Backend tests pass (and PostgreSQL tests when relevant).
- [ ] Frontend lint and build pass when frontend code changed.
- [ ] Documentation and changelog are updated.
- [ ] No secrets or private data are staged.
- [ ] CI is green.

## Security and secret-handling expectations

Never commit or expose:

- `.env` files or real API keys (`GEMINI_API_KEY`, `TAVILY_API_KEY`)
- `SENDER_PASSWORD`, Gmail app passwords, or SMTP credentials
- `AUTH_SECRET` values
- JWT tokens, verification tokens, or password-reset tokens
- `profile.json`, `bookmarks.json`, or real user account data
- `autoapply.json` or `autoapply_report.json` (they may contain personal
  contact details, screening answers, or application history)
- SQLite/PostgreSQL database files, `*.db`, `*.db-shm`, `*.db-wal`
- Runtime logs (`*.log`) that may contain request data
- Resume files or other personal documents

Use `.env.example` and `autoapply.json.example` as templates with
placeholder values only.

Additional rules:

- `AUTH_DEV_SHOW_TOKENS=1` is for local development only. Never enable it
  in a public deployment or document it as a production option.
- `AUTH_REQUIRED=1` requires a long random `AUTH_SECRET`; do not rely on
  the development fallback secret in production.
- Auto-apply must remain a local operator tool. Do not add API routes or
  web-service code that launches browsers or submits applications.
- Auto-apply must not store credentials, solve or bypass CAPTCHAs, or
  submit on blocked hosts.
- Keep link verification restricted to stored URLs and keep the SSRF
  guard in place.
- If you discover a security vulnerability, report it privately to the
  repository maintainer rather than opening a public issue with exploit
  details.
- If a secret is accidentally committed, treat it as compromised:
  revoke/rotate it immediately and remove it from history.

## Commit checklist

- [ ] Tests pass.
- [ ] README and `CHANGELOG.md` updated when relevant.
- [ ] No secrets committed (`.env`, `profile.json`, `bookmarks.json`,
      `autoapply.json`, `autoapply_report.json`, database files, logs).
- [ ] Render deployment triggered if the live app changed (maintainers).
- [ ] CI is green.

## Related documents

- [`README.md`](README.md) — project overview and setup.
- [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) — local development and
  testing.
- [`AGENTS.md`](AGENTS.md) — concise maintenance checklist.
- [`CHANGELOG.md`](CHANGELOG.md) — change history.
