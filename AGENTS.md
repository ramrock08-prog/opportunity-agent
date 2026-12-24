# Maintenance rules for this repository

These rules keep the published documentation in sync with the code. The
full contribution workflow, testing expectations, and documentation style
rules live in [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Definition of done

A change is not complete until:

1. **`README.md` is updated** when the change affects:
   - features or user-facing behavior
   - setup or run commands
   - API endpoints
   - environment variables
   - test counts
   - deployment or the live feed
   - known limitations
2. **`CHANGELOG.md` is updated** with a dated bullet.
3. **`docs/ARCHITECTURE.md`** is updated when data flow, schema, auth,
   discovery, auto-apply architecture, or infrastructure changes.
4. **`docs/API.md`** is updated when routes, request bodies, responses,
   errors, auth requirements, or rate limits change.
5. **`docs/AUTO_APPLY.md`** is updated when auto-apply settings, CLI
   flags, ATS classification, safeguards, or outcomes change.
6. **`docs/DEVELOPMENT.md`** is updated when setup, testing, development
   tokens, browser flows, probes, or troubleshooting change.
7. **`docs/DEPLOYMENT.md`** is updated when deployment configuration or
   production procedures change.
8. **`docs/PRODUCT.md`** is updated when product features or the
   Unstop/Internshala comparison change.
9. **`docs/INTERVIEW.md`** is updated when the story, verified metrics,
   or code tour changes.

## README checklist

- [ ] Feature list matches what the app actually does.
- [ ] Commands are portable and still work (backend, frontend, tests,
      curated import, auto-apply).
- [ ] Test counts match verified runs: 119 passed, 4 skipped without
      `TEST_POSTGRES_URL`; 123 passed with PostgreSQL; the PostgreSQL
      script runs 4 tests.
- [ ] Live URL and deployment description are accurate.
- [ ] No unverified live-feed counts are published. Prefer: "The live
      feed is updated through scheduled discovery and curated dataset
      imports."
- [ ] Limitations are honest and current.
- [ ] No manually maintained "Last updated" date; use Git history for
      revision tracking.
- [ ] Relative Markdown links resolve and referenced images exist.
- [ ] No machine-specific paths or local execution-policy workarounds in
      general installation instructions.

## Test commands

Run from the repository root with the virtual environment active:

```bash
python -m pytest -q
python scripts/test_postgres.py
cd frontend && npm run lint && npm run build
```

Verified baseline:

- `python -m pytest` → 119 passed, 4 skipped (SQLite; PostgreSQL tests
  skipped).
- Full suite with `TEST_POSTGRES_URL` set → 123 passed.
- `python scripts/test_postgres.py` → 4 passed (PostgreSQL integration
  tests only).
- `python scripts/e2e_bookmarks.py` and `python scripts/e2e_auth.py` →
  passed locally against disposable SQLite databases (require running
  servers and Microsoft Edge).
- Frontend `npm run lint` and `npm run build` → passed.
- `python -m ruff check .` → all checks passed.

## Commit checklist

- [ ] Tests pass.
- [ ] README/CHANGELOG and relevant `docs/` files updated.
- [ ] No secrets committed (`.env`, `profile.json`, `bookmarks.json`,
      `autoapply.json`, `autoapply_report.json`, database files, logs).
- [ ] Render deploy triggered if the live app changed (maintainers).
- [ ] CI is green.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full documentation,
testing, pull request, and security expectations.
