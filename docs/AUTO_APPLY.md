# Auto-apply guide

This document describes the optional autonomous application engine in
`autoapply.py`, `autoapply_browser.py`, and `auto_apply.py`.

> **Scope:** auto-apply is a **local operator CLI**. The public web service
> never launches a browser, and no API route triggers auto-apply. The CLI
> reads and writes the demo user workspace (user id `1`), the same
> workspace used when `AUTH_REQUIRED=0`.

> **Autonomous submission:** when the engine is enabled for submission
> (`"enabled": true`, or `--force`, without `--dry-run`), it fills and
> submits applications **without per-application approval**. Read
> [Responsible use](#responsible-use) before enabling it.

## Overview

The auto-apply engine:

1. Reads saved opportunities and the demo user's profile from the
   database.
2. Plans which opportunities are eligible to apply to and why.
3. Refuses job boards that prohibit automation and skips hosts with no
   supported ATS classification.
4. Opens each supported application page in a Playwright browser, fills
   form fields from the profile and explicit answers, uploads the resume,
   and submits.
5. Records every attempt in `auto_apply_runs` and writes a local
   `autoapply_report.json` summary.
6. Marks the application tracker as `applied` only after a confirmed
   submission.

## Architecture and execution flow

```text
autoapply.json + demo profile + saved opportunities + applied URLs
        |
        v
load_settings() -> CLI overrides -> AutoApplySettings validation
        |
        v
build_plan()
  - type enabled?
  - application URL present (falls back to source URL)?
  - already applied?
  - classify host: supported / blocked / unsupported / invalid
  - relevance score >= min_score?
  - sort by score, cap at max_per_run
        |
        v
run_auto_apply()
  - daily cap: submitted_today() (UTC day) vs daily_cap
  - build_answer_map() from profile + settings.answers
  - ApplicationBot (Playwright)
      - open application URL
      - detect CAPTCHA -> needs_review
      - fill standard fields, resume, checkboxes, radios, selects
      - required-but-empty check -> needs_review
      - submit (unless dry run / submit disabled) -> confirmation check
  - record_run() for each result and planner skip
  - confirmed "submitted" -> application tracker status "applied"
        |
        v
autoapply_report.json (gitignored) + auto_apply_runs rows
```

Key implementation files:

| File | Responsibility |
|---|---|
| `autoapply.py` | Settings, ATS classification, answer synthesis, planning, run log, daily cap, orchestration |
| `autoapply_browser.py` | Playwright browser lifecycle, field filling, CAPTCHA detection, submit and confirmation detection |
| `auto_apply.py` | Command-line interface, overrides, plan output, JSON summary, report file |
| `autoapply.json.example` | Configuration template |

The planning and run-log code does not require Playwright at import time;
Playwright is only imported when a browser run starts.

## Supported ATS platforms

`autoapply.SUPPORTED_ATS` maps these host suffixes to ATS labels. Matching
is case-insensitive, strips a leading `www.`, and accepts either the exact
host or any subdomain (`host == suffix` or `host.endswith("." + suffix)`).

| Host suffix | ATS label | Submit handling |
|---|---|---|
| `greenhouse.io` | `greenhouse` | ATS-specific submit selectors |
| `lever.co` | `lever` | ATS-specific submit selectors; `/apply` is appended when the URL does not end with `/apply` |
| `ashbyhq.com` | `ashby` | ATS-specific submit selectors |
| `workable.com` | `workable` | Generic submit selectors |
| `smartrecruiters.com` | `smartrecruiters` | Generic submit selectors |
| `recruitee.com` | `recruitee` | Generic submit selectors |
| `jobvite.com` | `jobvite` | Generic submit selectors |
| `breezy.hr` | `breezy` | Generic submit selectors |

All supported hosts use the same label-based form filling. Dedicated
submit selectors exist for Greenhouse, Lever, and Ashby; the remaining
supported ATS hosts use `SUBMIT_SELECTORS["_generic"]`.

Do not assume every form on a supported ATS is fully supported. Form
markup, required custom questions, CAPTCHAs, and multi-step flows vary by
employer and can stop an application at `needs_review`.

## Unsupported and blocked platforms

### Blocked hosts

These host suffixes are refused during planning, before a browser opens.
The opportunity is reported as `skipped` with the reason below.

| Host suffix | Reason |
|---|---|
| `linkedin.com` | LinkedIn prohibits automated applications. |
| `indeed.com` | Indeed prohibits automated applications. |
| `glassdoor.com` | Glassdoor forbids automated interaction. |
| `ziprecruiter.com` | ZipRecruiter forbids automated applications. |
| `monster.com` | Monster's terms disallow automated applications. |
| `dice.com` | Dice disallows automated applications. |
| `unstop.com` | Unstop requires a signed-in interactive session. |
| `internshala.com` | Internshala requires manual submission. |
| `naukri.com` | Naukri disallows automated applications. |
| `wellfound.com` | Wellfound forbids automated applications. |
| `handshake.com` | Handshake requires a signed-in session. |

### Other hosts

Any host that is not in the supported or blocked lists is classified as
`unsupported` with the reason `No adapter for this site.` and skipped by
the planner.

`allow_generic` exists in the settings schema and is checked by the
browser driver when an entry has no ATS label (`ats == "generic"`).
However, `build_plan` only produces `apply` entries for supported ATS
hosts, so unknown hosts are not submitted through the normal CLI plan,
even if `allow_generic` is `true`.

## Prerequisites

- Python 3.10+ with the runtime dependencies installed.
- Development dependencies for Playwright and pgserver:
  `python -m pip install -r requirements-dev.txt`.
- A saved profile in the demo workspace (user id `1`). In demo mode
  (`AUTH_REQUIRED=0`), this is the profile edited in the web dashboard.
- At least one saved opportunity with an application URL on a supported
  ATS host.
- `autoapply.json` copied from `autoapply.json.example` and configured.
- A local resume file (and optional cover letter) at a valid path.
- A browser: Microsoft Edge is the default (`browser_channel: "msedge"`).
  If Edge is unavailable, the driver falls back to bundled Chromium when
  installed with `playwright install`. Set `browser_channel` to `""` to
  use bundled Chromium directly.
- Playwright itself (`playwright install`) unless a system browser channel
  is available and launches successfully.

## Installation

```bash
python -m pip install -r requirements-dev.txt
playwright install
```

`playwright install` downloads bundled Chromium. If you use the default
Microsoft Edge channel and it launches successfully, the bundled download
is not required.

Create the local configuration file:

```bash
cp autoapply.json.example autoapply.json
```

On Windows PowerShell use `Copy-Item autoapply.json.example autoapply.json`.
`autoapply.json` is gitignored and must never be committed.

## Configuration using `autoapply.json.example`

The template contains:

```json
{
  "enabled": false,
  "types": ["internship", "job"],
  "min_score": 40,
  "daily_cap": 10,
  "max_per_run": 20,
  "submit": true,
  "headless": true,
  "browser_channel": "msedge",
  "delay_seconds": 3.0,
  "resume_path": "C:/Users/you/Documents/resume.pdf",
  "cover_letter_path": "",
  "email": "",
  "allow_generic": false,
  "answers": {
    "Are you legally authorized to work in the country of the job?": "Yes",
    "Will you now or in the future require sponsorship?": "No",
    "What is your current GPA?": "8.5/10",
    "When can you start?": "Immediately",
    "Are you willing to relocate?": "Yes",
    "How did you hear about this role?": "Company careers page"
  }
}
```

Settings reference:

| Setting | Dataclass default | Template value | Meaning |
|---|---|---|---|
| `enabled` | `false` | `false` | Must be `true` for a normal autonomous run. `--force` overrides it; `--dry-run` also runs while disabled. |
| `types` | `["internship", "job"]` | `["internship", "job"]` | Opportunity types eligible for auto-apply. Must contain at least one type. |
| `min_score` | `0` | `40` | Minimum relevance score (0–100). A score below this skips the opportunity. `0` disables the threshold. |
| `daily_cap` | `10` | `10` | Maximum confirmed submissions per UTC day. |
| `max_per_run` | `20` | `20` | Maximum planned applications per run; `--limit` overrides it. |
| `submit` | `true` | `true` | When `true` and not in dry-run mode, the engine submits. When `false`, forms are filled but never submitted. |
| `headless` | `true` | `true` | Run the browser without a visible window. `--headful` sets this to `false`. |
| `browser_channel` | `"msedge"` | `"msedge"` | Browser channel passed to Playwright. Falls back to bundled Chromium if the channel fails to launch. |
| `delay_seconds` | `3.0` | `3.0` | Validated as a non-negative number. It is not currently applied as a wait between submissions by the browser driver. |
| `resume_path` | `""` | example path | Local path to the resume file uploaded to file inputs. |
| `cover_letter_path` | `""` | `""` | Local path uploaded to file inputs whose label contains `cover`. |
| `email` | `""` | `""` | Contact email used on forms. Falls back to the account email, except the demo account's `@opportunity.local` address is treated as empty. |
| `allow_generic` | `false` | `false` | Gates generic submission in the browser driver. The planner still skips unknown hosts. |
| `answers` | `{}` | sample answers | Explicit screening answers keyed by question text. |

Validation and loading behavior:

- Missing `autoapply.json` returns the safe defaults (`enabled: false`).
- Invalid JSON raises `RuntimeError` and the CLI stops with an error.
- Unknown keys are ignored.
- `types` must contain at least one non-empty string.
- `min_score`, `daily_cap`, and `max_per_run` must be non-negative
  integers; booleans are rejected.
- `delay_seconds` must be a non-negative number.
- `answers` must be an object; keys are normalized (lowercase, punctuation
  collapsed to spaces) and empty values are dropped.
- `submit` defaults to `true`, but `enabled` defaults to `false`, so no
  submission occurs until the operator explicitly enables it or passes
  `--force`.

## Resume configuration

- Set `resume_path` to a local resume file. Use an absolute path to avoid
  working-directory ambiguity.
- Set `cover_letter_path` to upload a cover letter when a file input's
  combined label text (labels, `aria-label`, `placeholder`, `name`, `id`,
  `data-field-label`) contains `cover`.
- Other file inputs use `resume_path`.
- If a configured path is empty or the file does not exist, the driver
  skips the upload and does not count it as filled.
- File inputs are excluded from the required-but-empty check. A missing or
  invalid `resume_path` can therefore leave the resume unattached without
  triggering `needs_review`. Verify the upload during `--dry-run` and on
  the ATS confirmation page.
- Resume files are uploaded from the local path; they are not copied into
  the repository or stored in the run log.

## Screening-answer configuration

Answers come from two sources:

1. **Profile-derived values** from the demo user's profile:
   first name, last name, full name/name, email, phone/mobile,
   city/location (first preferred location), LinkedIn, GitHub,
   portfolio/website, college/university/school, degree, branch/major,
   graduation year, year of study, and skills.
2. **Explicit `answers`** in `autoapply.json`. These override
   profile-derived values for the same normalized key.

The browser driver resolves each field label with `resolve_answer`:

- exact normalized match wins;
- otherwise the longest answer key that is a substring of the label, or
  the label that is a substring of an answer key, is used;
- checkboxes map `yes`/`true`/`1`/`y` to checked and
  `no`/`false`/`0`/`n` to unchecked;
- radio groups select an option whose label contains the answer text;
- selects match option value, exact text, or a text substring.

The engine never guesses an answer. If a required field remains empty, the
application stops at `needs_review` with the missing question labels in the
reason.

> The CLI uses the demo user workspace. Its account email ends with
> `opportunity.local` and is treated as empty, so set `email` explicitly
> in `autoapply.json` if forms require one.

## Planning mode (`--plan`)

```bash
python auto_apply.py --plan
```

- Builds the plan and prints applicable items (ATS label, score, title,
  application URL) and skipped items with reasons (first 20 skipped items
  printed).
- Does **not** open a browser or require Playwright.
- Does **not** check `enabled`; it shows the plan even when auto-apply is
  disabled.
- Does **not** submit, write run-log rows, or write `autoapply_report.json`.
- Applies CLI overrides (`--limit`, `--min-score`, `--types`) before
  building the plan.

Use this first to confirm which listings are eligible, which ATS hosts
were detected, and why other listings are skipped.

## Dry-run mode (`--dry-run`)

```bash
python auto_apply.py --dry-run
```

- Opens the browser and fills each planned form.
- Never clicks submit; every processed item ends as `filled` unless it is
  stopped by a CAPTCHA, missing required answers, or a browser failure.
- Runs even when `"enabled": false`, because the disabled guard allows
  dry-run mode.
- Still respects `types`, `min_score`, `max_per_run`, ATS classification,
  blocked-host refusal, and applied-url deduplication.
- Does not consume the daily submission budget; `filled` outcomes are not
  counted as submissions.
- Records attempts in `auto_apply_runs` and writes the report when results
  exist.

Inspect the browser output and the report to confirm resume upload and
field filling before enabling real submissions.

## Actual submission mode

```bash
# Requires "enabled": true in autoapply.json
python auto_apply.py

# Or override the disabled setting for one run
python auto_apply.py --force
```

When `enabled` is true (or `--force` is passed), `submit` is true, and
`--dry-run` is not passed:

1. The plan is built and capped by `max_per_run`.
2. The daily budget is `daily_cap - submitted_today()`.
3. For each planned item, the driver opens the page, fills fields, checks
   for CAPTCHA and missing required questions, and clicks the submit
   button.
4. After clicking submit, the driver waits 2.5 seconds and looks for a
   confirmation signal: a URL change away from a URL containing `apply`,
   or one of the confirmation phrases (`thank you`, `thanks for
   applying`, `application submitted`, `application received`, `we
   received your application`, `successfully submitted`, `your application
   has been`).
5. A confirmed submission is recorded as `submitted`, and the tracker row
   for the opportunity's source URL is set to `applied` with a note.
6. An unconfirmed submission is recorded as `needs_review`, not
   `submitted`.

The CLI exits with status `1` and prints `Auto-apply stopped: ...` if the
engine raises a runtime error (for example, Playwright is not installed or
the browser cannot launch). Otherwise it exits `0`.

## CLI flags

| Flag | Verified behavior |
|---|---|
| `--plan` | Prints the plan and exits without a browser, submission, run-log rows, or report. Ignores `enabled`. |
| `--dry-run` | Fills forms in a browser but never submits. Runs even when `enabled` is false. Does not consume daily submission budget. |
| `--force` | Runs even when `enabled` is false. Does **not** bypass `daily_cap`, `max_per_run`, `min_score`, `types`, ATS classification, or blocked-host refusal. Because `submit` defaults to `true`, `--force` without `--dry-run` can submit immediately. |
| `--headful` | Sets `headless` to `false` so the browser window is visible. Useful for debugging and observing a run; it does not change submission behavior. |
| `--limit N` | Overrides `max_per_run` for the run. It does not change `daily_cap`; the daily budget still caps confirmed submissions. |
| `--min-score N` | Overrides `min_score` for the run. |
| `--types a,b` | Overrides the enabled opportunity types for the run (comma-separated). |
| `--json` | Prints the outcome object as JSON. If results exist, the report file is still written and the report-path line is still printed after the JSON. |

`--plan` and `--dry-run` are mutually useful previews, but `--plan` takes
precedence: if both are passed, the CLI prints the plan and exits without
opening a browser.

## Per-run limits

- `max_per_run` (default `20`, or `--limit N`) caps how many applicable
  items are kept in the plan. Items beyond the cap are changed to `skip`
  with the reason `Beyond max_per_run for this run.`
- During a submission run, the remaining daily budget is tracked as
  `daily_cap - submitted_today()`. Once the budget reaches zero, remaining
  planned items are recorded as `skipped` with the reason
  `Run budget exhausted (daily cap).`
- In dry-run mode, or when `submit` is false, the run budget is the number
  of planned items rather than the daily budget.

## Daily limits

- `daily_cap` defaults to `10`.
- `submitted_today()` counts `auto_apply_runs` rows for the user where
  `decision = 'submitted'` and `created_at` is on or after the current UTC
  date (`YYYY-MM-DD`).
- Only confirmed `submitted` outcomes consume the daily cap. `filled`,
  `needs_review`, `failed`, and `skipped` outcomes do not.
- If the daily cap is already reached and a real submission run starts,
  the engine logs `Daily cap reached (...) Nothing submitted.` and submits
  nothing.
- To raise the cap, change `daily_cap` in `autoapply.json`; do this
  deliberately.

## Duplicate application prevention

`build_plan` skips an opportunity when its application URL is already in
the applied set. `applied_urls()` builds that set from:

- the user's application tracker rows with status `applied`
  (`source_url`); and
- prior `auto_apply_runs` rows with `decision = 'submitted'`
  (`opportunity_url`).

The skipped reason is `Already submitted by auto-apply.`

> The check compares the opportunity's **application URL** with the stored
> **source URLs** in the applied set. If a listing's application URL
> differs from its source URL, the check may not match; review the plan
> and tracker when URLs differ.

Manual tracker changes also affect the plan: marking an opportunity as
`applied` in the dashboard prevents the planner from selecting it when
the URLs match.

## Application execution logs

Two local records are produced:

1. **`auto_apply_runs` table** — one row per processed result and per
   planner skip:
   - `run_id`, `user_id`
   - `opportunity_url`, `application_url`
   - `title`, `organization`, `ats`
   - `decision` (`submitted`, `filled`, `needs_review`, `failed`,
     `skipped`)
   - `reason` (truncated to 300 characters)
   - `created_at`
2. **`autoapply_report.json`** — written in the repository root when the
   run has results. It is gitignored and contains:
   - `run_id`
   - `summary` (`submitted`, `filled`, `needs_review`, `failed`,
     `planned`, `run_id`)
   - `results` (each entry includes the plan fields plus `decision`,
     `detail`, and `reason`)

The run log does not store resume contents or screening-answer values.
`load_runs()` in `autoapply.py` returns the most recent run rows for a
user (default limit 200). There is no API endpoint for the auto-apply run
log; inspect it through the database or Python helpers.

## CAPTCHA handling

Before filling fields, the browser driver checks the page HTML for CAPTCHA
markers: `recaptcha`, `hcaptcha`, `cf-turnstile`, and `g-recaptcha`.

If a marker is present, the item stops as:

- decision: `needs_review`
- reason: `A CAPTCHA blocks automated submission.`

The engine never solves or bypasses CAPTCHAs. Complete those applications
manually on the official page.

## Unknown required questions

After filling fields, the driver scans visible required inputs (HTML
`required` or `aria-required`, excluding hidden/submit/button/file
inputs). If any required field is empty or unchecked, the item stops as:

- decision: `needs_review`
- reason: `Required questions need your answer: <labels...>` (up to four
  labels are included in the reason; `detail` reports the filled count)

Add the missing question text to `answers` in `autoapply.json` using
wording that matches the field label, or complete the application
manually. The engine does not guess.

## Failure handling

| Decision | Meaning |
|---|---|
| `submitted` | The submit button was clicked and a confirmation signal was detected. Marks the tracker as `applied`. |
| `filled` | The form was filled but submission was disabled (dry run, `submit: false`, or a generic entry without `allow_generic`). Nothing was submitted by the engine. |
| `needs_review` | CAPTCHA detected; required questions are empty; submit button not found; or the submit button was clicked but no confirmation signal was detected. In the last case the form may have been sent—check the ATS page or email manually before retrying. |
| `failed` | A Playwright timeout or browser error occurred while opening or filling the page. |
| `skipped` | The planner excluded the opportunity (type, missing link, already applied, blocked/unsupported host, below `min_score`, beyond `max_per_run`) or the daily run budget was exhausted. |

Other failure behavior:

- Missing Playwright or a browser launch failure raises a runtime error;
  the CLI prints `Auto-apply stopped: ...` and exits `1`.
- A CAPTCHA, unknown required question, or missing submit button never
  results in a blind retry.
- ATS form changes can produce `needs_review` or `failed`; review the
  report and complete the application manually.

## Troubleshooting

| Symptom | What to check |
|---|---|
| `Auto-apply is disabled. Set "enabled": true ...` | Set `"enabled": true` in `autoapply.json` or pass `--force`. Remember `--force` can submit if `submit` is true and `--dry-run` is not passed. |
| `Auto-apply needs Playwright. Install it ...` | Run `python -m pip install -r requirements-dev.txt` and `playwright install`, or install Microsoft Edge for the default `msedge` channel. |
| `Could not launch a browser` | Install a browser (`playwright install`), set `browser_channel` to an installed channel, or set it to `""` to use bundled Chromium. |
| Nothing to submit | Run `--plan` and read the skip reasons: disabled type, missing application link, already applied, blocked/unsupported host, below `min_score`, or beyond `max_per_run`. |
| `Daily cap reached` | The UTC-day confirmed submission count reached `daily_cap`. Wait for the next UTC day or deliberately raise `daily_cap`. |
| `needs_review` for a CAPTCHA | Complete the application manually; CAPTCHAs are never solved. |
| `needs_review` for required questions | Add the missing question wording to `answers` in `autoapply.json` and retry with `--dry-run` first. |
| `needs_review` after submit | The submit button was clicked but confirmation was not detected. Check the ATS page/email manually before retrying; the application may already exist. |
| Resume not uploaded | Confirm `resume_path` is an absolute path to an existing file. A missing file is skipped silently and file inputs are not part of the required-empty check. |
| `autoapply.json contains invalid JSON` | Validate the file with a JSON parser; trailing commas and comments are not valid JSON. |
| Form fields left empty | Check that the field label matches a profile-derived answer or an explicit `answers` key. Add explicit answers for custom questions. |
| `--json` output is followed by report text | When results exist, the CLI still writes `autoapply_report.json` and prints the report-path line after the JSON. |

## Security considerations

- `autoapply.json` can contain personal contact details and screening
  answers. It is gitignored; do not commit, paste, or share it.
- `autoapply_report.json` is gitignored and contains titles,
  organizations, URLs, ATS labels, decisions, reasons, and page URLs. Do
  not commit it.
- The engine stores no portal credentials and does not sign in to job
  boards. It only works on publicly reachable official ATS application
  pages.
- Blocked hosts are refused by host suffix before any browser opens.
- The browser session is created per run (`ApplicationBot` opens a new
  context and closes it afterward); no persistent browser profile is
  configured.
- A CAPTCHA stops automation. The engine does not attempt to solve,
  outsource, or bypass CAPTCHAs or assessments.
- Answers are only taken from the profile and `autoapply.json`; the
  engine never invents facts.
- The public web service does not expose auto-apply routes or launch
  browsers.
- Run with the lowest caps that meet your needs, review `--plan` and
  `--dry-run` before enabling submission, and inspect the run log and
  tracker afterward.

## Responsible use

- **Autonomous submission happens without per-application approval when
  enabled.** You are responsible for every application submitted by the
  engine, including the accuracy of your profile, resume, and screening
  answers.
- Apply only to roles you actually want and are eligible for. Per-run and
  daily caps are guardrails, not a license to apply at volume.
- Respect each employer's and ATS provider's terms and instructions. The
  engine refuses hosts that prohibit automation; do not modify the block
  list to bypass those rules.
- Do not use auto-apply to circumvent CAPTCHAs, assessments, identity
  checks, or sign-in requirements.
- Always verify submission status on the official ATS page or email.
  `needs_review` after a submit click means the outcome is unconfirmed,
  not that nothing was sent.
- A reachable form is not proof that a role is open or that you are
  eligible. Confirm deadlines and eligibility on the official page.
- The engine is not a substitute for reviewing your application. Use
  `--dry-run` and `--headful` to observe behavior before trusting an
  unattended run.

## Related documentation

- [`README.md`](../README.md) — project overview and quick start.
- [`docs/ARCHITECTURE.md`](ARCHITECTURE.md#auto-apply) — system-level
  auto-apply flow.
- [`docs/API.md`](API.md) — API reference (auto-apply has no API routes).
- [`docs/DEVELOPMENT.md`](DEVELOPMENT.md) — local development and testing.
