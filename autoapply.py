"""Autonomous application engine for Opportunity Agent.

This module holds the *testable* half of auto-apply:

- settings loaded from ``autoapply.json`` (gitignored),
- ATS classification of an application URL,
- screening-answer synthesis from the user profile,
- run planning (which opportunities to submit, and why),
- persistence of every run in ``auto_apply_runs``.

The browser-driven half lives in :mod:`autoapply_browser` and is imported
lazily, so importing this module never requires Playwright.

Honesty rule: this engine only submits through official company career
pages (ATS hosts). It refuses job boards that ban automation, and it
never invents an answer it does not have. Unknown required questions are
reported as ``needs_review`` rather than guessed.
"""

import json
import os
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from profile import UserProfile, load_profile
from urllib.parse import urlparse

from application_tracker import (
    load_applications,
    set_application_status,
)
from database import (
    DEMO_USER_ID,
    DatabaseError,
    get_connection,
    utc_now,
)
from opportunity import Opportunity
from scorer import score_opportunity

BASE_DIR = Path(__file__).resolve().parent
SETTINGS_FILE = BASE_DIR / "autoapply.json"

# Host suffix -> adapter name. These are official applicant-tracking
# systems whose application forms are designed to be filled by a human
# (and, with care, by a browser agent).
SUPPORTED_ATS = {
    "greenhouse.io": "greenhouse",
    "lever.co": "lever",
    "ashbyhq.com": "ashby",
    "workable.com": "workable",
    "smartrecruiters.com": "smartrecruiters",
    "recruitee.com": "recruitee",
    "jobvite.com": "jobvite",
    "breezy.hr": "breezy",
}

# Host suffix -> reason we never submit there. These platforms publish
# rules against automated applications, or need a signed-in session we
# cannot verify.
BLOCKED_HOSTS = {
    "linkedin.com": "LinkedIn prohibits automated applications.",
    "indeed.com": "Indeed prohibits automated applications.",
    "glassdoor.com": "Glassdoor forbids automated interaction.",
    "ziprecruiter.com": "ZipRecruiter forbids automated applications.",
    "monster.com": "Monster's terms disallow automated applications.",
    "dice.com": "Dice disallows automated applications.",
    "unstop.com": "Unstop requires a signed-in interactive session.",
    "internshala.com": "Internshala requires manual submission.",
    "naukri.com": "Naukri disallows automated applications.",
    "wellfound.com": "Wellfound forbids automated applications.",
    "handshake.com": "Handshake requires a signed-in session.",
}

DECISIONS = ("submitted", "filled", "needs_review", "failed", "skipped")


def utc_stamp() -> str:
    """Return a compact UTC stamp used in run identifiers."""
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


# --------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------


@dataclass
class AutoApplySettings:
    """Operator-controlled auto-apply configuration.

    Every field has a safe default. ``submit`` defaults to ``True`` so a
    plain run is autonomous, but ``enabled`` defaults to ``False`` so
    nothing is ever sent until the operator turns it on.
    """

    enabled: bool = False

    # Only these opportunity types are ever submitted.
    types: list[str] = field(
        default_factory=lambda: ["internship", "job"]
    )

    # Skip anything scoring below this relevance score (0-100).
    min_score: int = 0

    # Safety caps.
    daily_cap: int = 10
    max_per_run: int = 20

    # Fill and submit, or fill and stop (dry run per item).
    submit: bool = True

    # Browser behaviour.
    headless: bool = True
    browser_channel: str = "msedge"
    delay_seconds: float = 3.0

    # Documents uploaded with each application.
    resume_path: str = ""
    cover_letter_path: str = ""

    # Contact e-mail used on forms. Falls back to the account e-mail.
    email: str = ""

    # Explicit screening answers keyed by question text. Values are used
    # verbatim; a question with no answer is left for review.
    answers: dict[str, str] = field(default_factory=dict)

    # Submit on ATS hosts that have no dedicated adapter (best effort).
    allow_generic: bool = False

    def __post_init__(self):
        self.types = [
            item.strip().lower()
            for item in self.types
            if isinstance(item, str) and item.strip()
        ]

        if not self.types:
            raise ValueError("types must list at least one type.")

        for name in ("min_score", "daily_cap", "max_per_run"):
            value = getattr(self, name)

            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{name} must be an integer.")

            if value < 0:
                raise ValueError(f"{name} cannot be negative.")

        if not isinstance(self.answers, dict):
            raise ValueError("answers must be an object of text values.")

        self.answers = {
            normalize_question(key): str(value)
            for key, value in self.answers.items()
            if isinstance(key, str) and value not in (None, "")
        }

        self.delay_seconds = float(self.delay_seconds)

        if self.delay_seconds < 0:
            raise ValueError("delay_seconds cannot be negative.")

    def to_dict(self) -> dict:
        return asdict(self)


def _settings_from_dict(data: dict) -> AutoApplySettings:
    if not isinstance(data, dict):
        raise ValueError("autoapply.json must contain a JSON object.")

    allowed = AutoApplySettings.__dataclass_fields__.keys()
    clean = {key: value for key, value in data.items() if key in allowed}
    return AutoApplySettings(**clean)


def load_settings(path: Path | None = None) -> AutoApplySettings:
    """Load settings from disk, or return safe defaults."""
    target = path or SETTINGS_FILE

    if not target.exists():
        return AutoApplySettings()

    try:
        data = json.loads(target.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, OSError) as error:
        raise RuntimeError(
            "autoapply.json contains invalid JSON."
        ) from error

    return _settings_from_dict(data)


def save_settings(
    settings: AutoApplySettings,
    path: Path | None = None,
) -> None:
    """Persist settings as pretty JSON."""
    target = path or SETTINGS_FILE
    target.write_text(
        json.dumps(settings.to_dict(), indent=2, ensure_ascii=False)
        + "\n",
        encoding="utf-8",
    )


def account_email(user_id: int = DEMO_USER_ID) -> str:
    """Return the account e-mail used as the fallback contact address."""
    try:
        with get_connection() as connection:
            row = connection.execute(
                "SELECT email FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
    except DatabaseError:
        return ""

    if row is None or (row["email"] or "").endswith(
        "opportunity.local"
    ):
        return ""

    return row["email"] or ""


# --------------------------------------------------------------------
# ATS classification
# --------------------------------------------------------------------


def _host_of(url: str) -> str:
    candidate = (url or "").strip()

    if not candidate:
        return ""

    if "://" not in candidate:
        candidate = "https://" + candidate

    try:
        parsed = urlparse(candidate)
    except ValueError:
        return ""

    host = (parsed.netloc or "").lower().split("@")[-1]
    host = host.split(":")[0]

    if host.startswith("www."):
        host = host[4:]

    return host


def _host_matches(host: str, suffix: str) -> bool:
    return host == suffix or host.endswith("." + suffix)


def classify_application_url(url: str) -> dict:
    """Classify one application URL for automation safety.

    Returns a dict with ``host``, ``ats``, ``mode`` and ``reason``,
    where ``mode`` is ``supported``, ``blocked``, ``unsupported`` or
    ``invalid``.
    """
    host = _host_of(url)

    if not host:
        return {
            "host": "",
            "ats": "",
            "mode": "invalid",
            "reason": "No usable application link.",
        }

    for suffix, reason in BLOCKED_HOSTS.items():
        if _host_matches(host, suffix):
            return {
                "host": host,
                "ats": "",
                "mode": "blocked",
                "reason": reason,
            }

    for suffix, ats in SUPPORTED_ATS.items():
        if _host_matches(host, suffix):
            return {
                "host": host,
                "ats": ats,
                "mode": "supported",
                "reason": f"Supported ATS: {ats}.",
            }

    return {
        "host": host,
        "ats": "",
        "mode": "unsupported",
        "reason": "No adapter for this site.",
    }


# --------------------------------------------------------------------
# Answer synthesis
# --------------------------------------------------------------------


def split_name(full_name: str) -> tuple[str, str]:
    """Split a display name into (first, last) without losing parts."""
    parts = (full_name or "").strip().split()

    if not parts:
        return "", ""

    if len(parts) == 1:
        return parts[0], ""

    return parts[0], " ".join(parts[1:])


def normalize_question(text: str) -> str:
    """Lower-case a question and collapse punctuation to single spaces."""
    cleaned = re.sub(r"[^a-z0-9]+", " ", (text or "").lower())
    return " ".join(cleaned.split())


def resolve_answer(answers: dict, label: str) -> str:
    """Find the best answer for a form label.

    Exact normalized matches win. Otherwise the longest answer key that
    is a substring of the label (or vice versa) is used, which lets one
    "linkedin profile" answer satisfy "LinkedIn Profile URL".
    """
    key = normalize_question(label)

    if not key:
        return ""

    if key in answers:
        return answers[key]

    best_value = ""
    best_length = 0

    for candidate, value in answers.items():
        if not value:
            continue

        if candidate in key or key in candidate:
            if len(candidate) > best_length:
                best_value, best_length = value, len(candidate)

    return best_value


def build_answer_map(
    profile: UserProfile,
    settings: AutoApplySettings,
    email: str = "",
) -> dict:
    """Build a normalized question -> answer map from the profile.

    Only facts the user actually supplied are included. Explicit
    ``settings.answers`` override profile-derived values.
    """
    answers: dict[str, str] = {}

    def put(key: str, value) -> None:
        if value in (None, ""):
            return

        answers[normalize_question(key)] = str(value).strip()

    first, last = split_name(profile.name)
    put("first name", first)
    put("last name", last)
    put("full name", profile.name)
    put("name", profile.name)

    put("email", settings.email or email)
    put("phone", profile.phone)
    put("mobile", profile.phone)

    if profile.preferred_locations:
        put("city", profile.preferred_locations[0])
        put("location", profile.preferred_locations[0])

    put("linkedin", profile.linkedin)
    put("linkedin profile", profile.linkedin)
    put("github", profile.github)
    put("github profile", profile.github)
    put("portfolio", profile.portfolio)
    put("website", profile.portfolio)
    put("personal website", profile.portfolio)

    put("college", profile.college)
    put("university", profile.college)
    put("school", profile.college)
    put("degree", profile.degree)
    put("branch", profile.branch)
    put("major", profile.branch)
    put("graduation year", profile.graduation_year)
    put("year of study", profile.year_of_study)

    put("skills", ", ".join(profile.skills))

    for key, value in settings.answers.items():
        if value:
            answers[key] = value

    return answers


# --------------------------------------------------------------------
# Planning
# --------------------------------------------------------------------


def build_plan(
    opportunities: list[Opportunity],
    profile: UserProfile,
    settings: AutoApplySettings,
    applied_urls: set[str] | None = None,
) -> list[dict]:
    """Decide which opportunities to submit, and why.

    Returns one dict per opportunity with a ``decision`` of ``apply`` or
    ``skip`` plus a human-readable ``reason``. The result is sorted with
    applicable items first, by descending relevance score.
    """
    applied = applied_urls or set()
    plan: list[dict] = []

    for opportunity in opportunities:
        application_url = (
            opportunity.application_url or opportunity.source_url or ""
        ).strip()

        item = {
            "source_url": opportunity.source_url.strip(),
            "application_url": application_url,
            "title": opportunity.title,
            "organization": opportunity.organization,
            "type": opportunity.type,
            "ats": "",
            "score": None,
            "decision": "skip",
            "reason": "",
        }

        if opportunity.type not in settings.types:
            item["reason"] = (
                f"Type '{opportunity.type}' is not enabled for auto-apply."
            )
            plan.append(item)
            continue

        if not application_url:
            item["reason"] = "No application link."
            plan.append(item)
            continue

        if application_url in applied:
            item["reason"] = "Already submitted by auto-apply."
            plan.append(item)
            continue

        classification = classify_application_url(application_url)

        if classification["mode"] != "supported":
            item["reason"] = classification["reason"]
            item["ats"] = classification["ats"]
            plan.append(item)
            continue

        item["ats"] = classification["ats"]

        score = score_opportunity(opportunity, profile)["score"]
        item["score"] = score

        if settings.min_score and score < settings.min_score:
            item["reason"] = (
                f"Relevance score {score} is below the minimum "
                f"{settings.min_score}."
            )
            plan.append(item)
            continue

        item["decision"] = "apply"
        item["reason"] = f"Ready to apply via {classification['ats']}."
        plan.append(item)

    plan.sort(
        key=lambda entry: (
            entry["decision"] != "apply",
            -(entry["score"] or 0),
        )
    )

    ready = [entry for entry in plan if entry["decision"] == "apply"]
    skipped_extra = ready[settings.max_per_run :]

    for entry in skipped_extra:
        entry["decision"] = "skip"
        entry["reason"] = "Beyond max_per_run for this run."

    if skipped_extra:
        plan.sort(
            key=lambda entry: (
                entry["decision"] != "apply",
                -(entry["score"] or 0),
            )
        )

    return plan


# --------------------------------------------------------------------
# Persistence
# --------------------------------------------------------------------


def record_run(
    run_id: str,
    item: dict,
    decision: str,
    reason: str,
    user_id: int = DEMO_USER_ID,
) -> None:
    """Insert one auto-apply attempt into the run log."""
    if decision not in DECISIONS:
        raise ValueError(f"Unknown decision: {decision}")

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO auto_apply_runs(
                    run_id, user_id, opportunity_url, application_url,
                    title, organization, ats, decision, reason, created_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    user_id,
                    item.get("source_url", ""),
                    item.get("application_url", ""),
                    item.get("title", ""),
                    item.get("organization", ""),
                    item.get("ats", ""),
                    decision,
                    reason[:300],
                    utc_now(),
                ),
            )
    except DatabaseError as error:
        raise RuntimeError(
            "Could not record the auto-apply run."
        ) from error


def load_runs(
    user_id: int = DEMO_USER_ID,
    limit: int = 200,
) -> list[dict]:
    """Return the most recent auto-apply attempts for this user."""
    try:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT run_id, opportunity_url, application_url, title,
                       organization, ats, decision, reason, created_at
                FROM auto_apply_runs
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (user_id, max(1, int(limit))),
            ).fetchall()
    except DatabaseError as error:
        raise RuntimeError("Could not load auto-apply runs.") from error

    return [
        {
            "run_id": row["run_id"],
            "source_url": row["opportunity_url"],
            "application_url": row["application_url"],
            "title": row["title"],
            "organization": row["organization"],
            "ats": row["ats"],
            "decision": row["decision"],
            "reason": row["reason"] or "",
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def submitted_today(user_id: int = DEMO_USER_ID) -> int:
    """Count applications submitted today (UTC) for the daily cap."""
    today = datetime.now(timezone.utc).date().isoformat()

    try:
        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT COUNT(*) AS total FROM auto_apply_runs
                WHERE user_id = ? AND decision = 'submitted'
                  AND created_at >= ?
                """,
                (user_id, today),
            ).fetchone()
    except DatabaseError as error:
        raise RuntimeError(
            "Could not count today's submissions."
        ) from error

    return int(row["total"]) if row is not None else 0


def applied_urls(user_id: int = DEMO_USER_ID) -> set[str]:
    """Return every opportunity URL considered already applied to.

    Combines the manual tracker and this engine's own submissions.
    """
    urls = {
        item["source_url"]
        for item in load_applications(user_id)
        if item["status"] == "applied"
    }

    try:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT opportunity_url FROM auto_apply_runs
                WHERE user_id = ? AND decision = 'submitted'
                """,
                (user_id,),
            ).fetchall()
    except DatabaseError as error:
        raise RuntimeError(
            "Could not read submitted applications."
        ) from error

    urls.update(row["opportunity_url"] for row in rows)
    return {url for url in urls if url}


# --------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------


def _new_run_id() -> str:
    return f"{utc_stamp()}-{uuid.uuid4().hex[:8]}"


def run_auto_apply(
    settings: AutoApplySettings | None = None,
    profile: UserProfile | None = None,
    user_id: int = DEMO_USER_ID,
    opportunities: list[Opportunity] | None = None,
    dry_run: bool = False,
    force: bool = False,
    log=print,
) -> dict:
    """Submit applications autonomously.

    ``dry_run`` fills forms but never clicks submit. ``force`` runs even
    when ``settings.enabled`` is false (used by tests and one-off runs).
    Returns a summary dict.
    """
    settings = settings or load_settings()

    if not settings.enabled and not force and not dry_run:
        log(
            "Auto-apply is disabled. Set \"enabled\": true in "
            "autoapply.json (or pass --force) to run."
        )
        return {"run_id": "", "summary": {}, "results": []}

    profile = profile or load_profile(user_id)
    email = settings.email or account_email(user_id)
    opportunities = (
        opportunities
        if opportunities is not None
        else _load_all_opportunities()
    )

    plan = build_plan(
        opportunities,
        profile,
        settings,
        applied_urls(user_id),
    )

    run_id = _new_run_id()
    results: list[dict] = []

    already_today = submitted_today(user_id)
    remaining = max(0, settings.daily_cap - already_today)

    ready = [
        entry for entry in plan if entry["decision"] == "apply"
    ]

    if remaining == 0 and settings.submit and not dry_run:
        log(
            f"Daily cap reached ({settings.daily_cap} today). "
            "Nothing submitted."
        )
        ready = []

    from autoapply_browser import ApplicationBot

    answers = build_answer_map(profile, settings, email)
    budget = remaining if (settings.submit and not dry_run) else len(ready)

    if not ready:
        for entry in plan:
            if entry["decision"] == "skip":
                record_run(
                    run_id, entry, "skipped", entry["reason"], user_id
                )

        log("Nothing to submit this run.")
        return {
            "run_id": run_id,
            "summary": {
                "submitted": 0,
                "filled": 0,
                "needs_review": 0,
                "failed": 0,
                "planned": 0,
                "run_id": run_id,
            },
            "results": [],
        }

    with ApplicationBot(settings, answers, log=log) as bot:
        for entry in ready:
            if budget <= 0:
                record_run(
                    run_id, entry, "skipped",
                    "Run budget exhausted (daily cap).", user_id,
                )
                results.append(
                    {**entry, "decision": "skipped"}
                )
                continue

            if settings.submit and not dry_run:
                budget -= 1

            outcome = bot.apply(entry, dry_run=dry_run)
            decision = outcome["decision"]

            record_run(
                run_id, entry, decision, outcome["reason"], user_id
            )

            if decision == "submitted":
                set_application_status(
                    entry["source_url"],
                    "applied",
                    note=(
                        f"Auto-applied via {entry['ats']} "
                        f"(run {run_id})."
                    ),
                    user_id=user_id,
                )

            results.append(
                {
                    **entry,
                    "decision": decision,
                    "detail": outcome.get("detail", ""),
                    "reason": outcome["reason"],
                }
            )

    for entry in plan:
        if entry["decision"] == "skip":
            record_run(
                run_id, entry, "skipped", entry["reason"], user_id
            )

    summary = {
        decision: sum(
            1 for item in results if item["decision"] == decision
        )
        for decision in ("submitted", "filled", "needs_review", "failed")
    }
    summary["planned"] = len(ready)
    summary["run_id"] = run_id

    return {"run_id": run_id, "summary": summary, "results": results}


def _load_all_opportunities() -> list[Opportunity]:
    from storage import load_opportunities

    return load_opportunities()


def settings_path_display() -> str:
    """Return the settings file location for logs and docs."""
    return os.fspath(SETTINGS_FILE)
