"""Command-line runner for autonomous job/internship applications.

Examples::

    # Show what would be submitted, without opening a browser.
    python auto_apply.py --plan

    # Fill forms but never click submit.
    python auto_apply.py --dry-run

    # Autonomous run (requires "enabled": true in autoapply.json).
    python auto_apply.py --force --limit 5

A run only submits through the official ATS career pages listed in
``autoapply.SUPPORTED_ATS``. Job boards that ban automation are refused
and reported as skipped.
"""

import argparse
import json
from pathlib import Path
from profile import load_profile

from autoapply import (
    AutoApplySettings,
    build_plan,
    load_settings,
    run_auto_apply,
    settings_path_display,
)
from database import DEMO_USER_ID
from storage import load_opportunities

REPORT_FILE = Path(__file__).resolve().parent / "autoapply_report.json"


def _print_plan(plan: list[dict]) -> None:
    ready = [item for item in plan if item["decision"] == "apply"]
    skipped = [item for item in plan if item["decision"] == "skip"]

    print(f"\nApplicable now: {len(ready)}")
    print("-" * 60)

    for item in ready:
        score = item["score"] if item["score"] is not None else "-"
        print(
            f"[{item['ats']:>14}] score={score} "
            f"{item['title'][:48]}"
        )
        print(f"    {item['application_url']}")

    print(f"\nSkipped: {len(skipped)}")
    print("-" * 60)

    for item in skipped[:20]:
        print(f"- {item['title'][:44]}: {item['reason']}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Submit internship/job applications autonomously."
    )
    parser.add_argument(
        "--plan",
        action="store_true",
        help="Print the plan and exit without a browser.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fill forms but do not click submit.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Run even when settings.enabled is false.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Override the maximum applications this run.",
    )
    parser.add_argument(
        "--min-score",
        type=int,
        default=None,
        help="Override the minimum relevance score (0-100).",
    )
    parser.add_argument(
        "--types",
        default=None,
        help="Comma-separated types, e.g. internship,job.",
    )
    parser.add_argument(
        "--headful",
        action="store_true",
        help="Show the browser window (useful for debugging).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the summary as JSON.",
    )

    args = parser.parse_args()

    settings = load_settings()

    if args.limit is not None:
        settings.max_per_run = args.limit

    if args.min_score is not None:
        settings.min_score = args.min_score

    if args.types:
        settings.types = [
            part.strip() for part in args.types.split(",")
            if part.strip()
        ]

    if args.headful:
        settings.headless = False

    # Re-validate after CLI overrides.
    settings = AutoApplySettings(**settings.to_dict())

    profile = load_profile(DEMO_USER_ID)
    opportunities = load_opportunities()

    if args.plan:
        from autoapply import applied_urls

        plan = build_plan(
            opportunities,
            profile,
            settings,
            applied_urls(DEMO_USER_ID),
        )
        _print_plan(plan)
        return 0

    print("Opportunity Agent auto-apply")
    print(f"Settings file: {settings_path_display()}")
    print(f"Types: {', '.join(settings.types)}")
    print(f"Minimum score: {settings.min_score}")
    print(f"Daily cap: {settings.daily_cap}")
    print(f"Max this run: {settings.max_per_run}")
    print(
        "Mode: "
        + ("dry run (fill only)" if args.dry_run else "SUBMIT")
    )
    print("-" * 60)

    try:
        outcome = run_auto_apply(
            settings=settings,
            profile=profile,
            opportunities=opportunities,
            dry_run=args.dry_run,
            force=args.force,
        )
    except RuntimeError as error:
        print(f"\nAuto-apply stopped: {error}")
        return 1

    summary = outcome["summary"]

    if args.json:
        print(json.dumps(outcome, indent=2, ensure_ascii=False))
    else:
        for item in outcome["results"]:
            print(
                f"[{item['decision']:>12}] "
                f"{item['title'][:44]} - {item['reason']}"
            )

        print("-" * 60)

        for key in ("planned", "submitted", "filled", "needs_review",
                    "failed"):
            print(f"{key}: {summary.get(key, 0)}")

    if outcome["results"]:
        REPORT_FILE.write_text(
            json.dumps(outcome, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"\nReport written to {REPORT_FILE.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
