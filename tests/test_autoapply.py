import json
from profile import UserProfile

import pytest

from autoapply import (
    AutoApplySettings,
    applied_urls,
    build_answer_map,
    build_plan,
    classify_application_url,
    load_runs,
    load_settings,
    normalize_question,
    record_run,
    resolve_answer,
    save_settings,
    split_name,
    submitted_today,
)
from database import DEMO_USER_ID
from opportunity import Opportunity
from scorer import score_opportunity


def make_opportunity(
    title="Backend Intern",
    url="https://boards.greenhouse.io/acme/jobs/1",
    opp_type="internship",
    organization="Acme",
    application_url=None,
):
    return Opportunity(
        title=title,
        type=opp_type,
        organization=organization,
        source_url=url,
        application_url=(
            url if application_url is None else application_url
        ),
        confidence=0.9,
    )


# -- ATS classification ----------------------------------------------


def test_classify_supported_ats():
    for url, ats in (
        ("https://boards.greenhouse.io/acme/jobs/1", "greenhouse"),
        ("https://job-boards.greenhouse.io/acme/jobs/2", "greenhouse"),
        ("https://jobs.lever.co/acme/abc", "lever"),
        ("https://jobs.ashbyhq.com/acme/abc", "ashby"),
        ("https://apply.workable.com/acme/j/1", "workable"),
    ):
        result = classify_application_url(url)
        assert result["mode"] == "supported", url
        assert result["ats"] == ats, url


def test_classify_blocked_hosts():
    for url in (
        "https://www.linkedin.com/jobs/view/1",
        "https://in.indeed.com/viewjob?jk=1",
        "https://unstop.com/internship/1",
        "https://internshala.com/internship/1",
    ):
        result = classify_application_url(url)
        assert result["mode"] == "blocked", url
        assert result["reason"]


def test_classify_unsupported_and_invalid():
    assert (
        classify_application_url("https://careers.example.com/x")["mode"]
        == "unsupported"
    )
    assert classify_application_url("")["mode"] == "invalid"
    assert classify_application_url("   ")["mode"] == "invalid"


# -- Name and answer helpers -----------------------------------------


def test_split_name():
    assert split_name("Ram Charan") == ("Ram", "Charan")
    assert split_name("Madonna") == ("Madonna", "")
    assert split_name("  Ada  Lovelace  King ") == ("Ada", "Lovelace King")
    assert split_name("") == ("", "")


def test_normalize_question():
    assert normalize_question("First Name:") == "first name"
    assert (
        normalize_question("Are you authorized to work?")
        == "are you authorized to work"
    )


def test_resolve_answer_prefers_exact_then_longest():
    answers = {
        "linkedin": "short",
        "linkedin profile": "long",
        "phone": "123",
    }

    assert resolve_answer(answers, "Phone") == "123"
    assert resolve_answer(answers, "LinkedIn") == "short"
    assert (
        resolve_answer(answers, "LinkedIn Profile URL") == "long"
    )
    assert resolve_answer(answers, "Unknown field") == ""
    assert resolve_answer(answers, "") == ""


def test_build_answer_map_uses_profile_and_overrides():
    profile = UserProfile(
        name="Ram Charan",
        phone="9999999999",
        college="IIT Example",
        github="https://github.com/ram",
        linkedin="https://linkedin.com/in/ram",
        graduation_year=2028,
        skills=["Python", "ML"],
    )

    settings = AutoApplySettings(
        enabled=True,
        answers={
            "Are you authorized to work?": "Yes",
            "Phone": "111",
        },
    )

    answers = build_answer_map(profile, settings, "me@example.com")

    assert answers["first name"] == "Ram"
    assert answers["last name"] == "Charan"
    assert answers["email"] == "me@example.com"
    assert answers["phone"] == "111"  # explicit answer wins
    assert answers["college"] == "IIT Example"
    assert answers["graduation year"] == "2028"
    assert answers["are you authorized to work"] == "Yes"


def test_build_answer_map_prefers_settings_email():
    profile = UserProfile(name="A B")
    settings = AutoApplySettings(email="settings@example.com")

    answers = build_answer_map(profile, settings, "account@example.com")

    assert answers["email"] == "settings@example.com"


# -- Settings ---------------------------------------------------------


def test_settings_round_trip(tmp_path):
    path = tmp_path / "autoapply.json"

    save_settings(
        AutoApplySettings(
            enabled=True,
            min_score=40,
            answers={"Cover note": "Hello"},
        ),
        path,
    )

    loaded = load_settings(path)

    assert loaded.enabled is True
    assert loaded.min_score == 40
    assert loaded.answers["cover note"] == "Hello"


def test_settings_defaults_when_missing(tmp_path):
    loaded = load_settings(tmp_path / "does-not-exist.json")

    assert loaded.enabled is False
    assert loaded.types == ["internship", "job"]
    assert loaded.submit is True


def test_settings_validation():
    with pytest.raises(ValueError):
        AutoApplySettings(daily_cap=-1)

    with pytest.raises(ValueError):
        AutoApplySettings(types=[])

    with pytest.raises(ValueError):
        AutoApplySettings(answers=["not", "a", "dict"])


def test_settings_invalid_json_raises(tmp_path):
    path = tmp_path / "autoapply.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(RuntimeError):
        load_settings(path)


def test_settings_ignores_unknown_keys(tmp_path):
    path = tmp_path / "autoapply.json"
    path.write_text(
        json.dumps({"enabled": True, "nonsense": 5}),
        encoding="utf-8",
    )

    assert load_settings(path).enabled is True


# -- Planning ---------------------------------------------------------


def test_build_plan_decisions():
    profile = UserProfile()
    settings = AutoApplySettings(types=["internship", "job"])

    opportunities = [
        make_opportunity(),  # greenhouse -> apply
        make_opportunity(
            title="LinkedIn role",
            url="https://www.linkedin.com/jobs/view/1",
        ),  # blocked
        make_opportunity(
            title="No link", application_url=""
        ),  # no application link
        make_opportunity(title="Hack", opp_type="hackathon"),
    ]
    # "No link" still has a source URL, so clear it explicitly.
    opportunities[2].source_url = ""
    opportunities[2].application_url = ""

    plan = build_plan(opportunities, profile, settings)

    by_title = {item["title"]: item for item in plan}

    assert by_title["Backend Intern"]["decision"] == "apply"
    assert by_title["LinkedIn role"]["decision"] == "skip"
    assert "LinkedIn" in by_title["LinkedIn role"]["reason"]
    assert by_title["No link"]["decision"] == "skip"
    assert by_title["Hack"]["decision"] == "skip"
    assert "hackathon" in by_title["Hack"]["reason"]


def test_build_plan_skips_already_applied():
    profile = UserProfile()
    settings = AutoApplySettings()
    opportunity = make_opportunity()

    plan = build_plan(
        [opportunity],
        profile,
        settings,
        applied_urls={opportunity.application_url},
    )

    assert plan[0]["decision"] == "skip"
    assert "Already" in plan[0]["reason"]


def test_build_plan_min_score():
    profile = UserProfile()
    opportunity = make_opportunity()
    base_score = score_opportunity(opportunity, profile)["score"]

    strict = AutoApplySettings(min_score=base_score + 1)
    plan = build_plan([opportunity], profile, strict)
    assert plan[0]["decision"] == "skip"
    assert "below the minimum" in plan[0]["reason"]

    relaxed = AutoApplySettings(min_score=0)
    plan = build_plan([opportunity], profile, relaxed)
    assert plan[0]["decision"] == "apply"


def test_build_plan_respects_max_per_run():
    profile = UserProfile()
    settings = AutoApplySettings(max_per_run=2)

    opportunities = [
        make_opportunity(
            title=f"Intern {index}",
            url=f"https://boards.greenhouse.io/acme/jobs/{index}",
        )
        for index in range(5)
    ]

    plan = build_plan(opportunities, profile, settings)
    ready = [item for item in plan if item["decision"] == "apply"]

    assert len(ready) == 2


# -- Persistence ------------------------------------------------------


def test_run_log_persistence(isolated_db):
    item = {
        "source_url": "https://boards.greenhouse.io/acme/jobs/1",
        "application_url": "https://boards.greenhouse.io/acme/jobs/1",
        "title": "Backend Intern",
        "organization": "Acme",
        "ats": "greenhouse",
    }

    record_run("run-1", item, "submitted", "Submitted via greenhouse.")
    record_run("run-1", item, "failed", "Timed out.")

    runs = load_runs(DEMO_USER_ID)
    decisions = {run["decision"] for run in runs}

    assert decisions == {"submitted", "failed"}
    assert submitted_today(DEMO_USER_ID) == 1
    assert item["source_url"] in applied_urls(DEMO_USER_ID)


def test_record_run_rejects_unknown_decision(isolated_db):
    with pytest.raises(ValueError):
        record_run("run-x", {}, "exploded", "nope")


def test_applied_urls_empty_by_default(isolated_db):
    assert applied_urls(DEMO_USER_ID) == set()
    assert submitted_today(DEMO_USER_ID) == 0


def test_run_auto_apply_disabled_returns_empty(isolated_db):
    from autoapply import run_auto_apply

    outcome = run_auto_apply(
        settings=AutoApplySettings(enabled=False),
        profile=UserProfile(),
        opportunities=[make_opportunity()],
        log=lambda *args, **kwargs: None,
    )

    assert outcome["run_id"] == ""
    assert outcome["results"] == []
    assert outcome["summary"] == {}
