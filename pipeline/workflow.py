"""Orchestrator: intake -> triage -> retrieval -> drafting -> safety check -> report."""

import json
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from agents import intake, response_drafting, safety_checker, sop_retrieval
from providers.mock_messaging_provider import MockMessagingProvider
from triage import engine

from . import trusted_contact

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"


def append_log(log_dir: Path, name: str, record: dict) -> None:
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    record = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds")} | record
    with (log_dir / name).open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")


def run(scenario: dict, provider, log_dir: Path = LOG_DIR, sections: dict | None = None) -> dict:
    rubric = engine.load_rubric()
    sources = sop_retrieval.load_sources()
    sections = sop_retrieval.load_sections() if sections is None else sections

    missing = intake.validate(scenario)
    narrative = scenario["narrative"]
    age = str(scenario.get("age_group") or "unknown").strip().lower()
    is_minor = age not in ("adult", "unknown")  # "child" or "16" count as a minor
    indicators, errors = intake.extract(narrative, rubric, provider)
    result = engine.triage(narrative, indicators, rubric, degraded=bool(errors))
    review_reasons = list(errors)
    if rubric["categories"][result.category]["human_review"]:
        review_reasons.append(f"category {result.category} requires human review")
    if missing:
        review_reasons.append("missing information: " + ", ".join(missing))

    actions = list(rubric["categories"][result.category]["actions"])
    if is_minor:
        actions += rubric["minor_actions"]
        review_reasons.append("person is a minor: a trained adult must lead")
    retrieved = sop_retrieval.retrieve(
        result.category, [i.id for i in indicators], rubric, sections, sources,
        must_include=[a["sop"] for a in actions],
    )
    findings = []
    if retrieved:
        drafted, draft_errors = response_drafting.draft(
            narrative, result.category, actions, retrieved, provider
        )
        review_reasons += draft_errors
        errors += draft_errors
        if not draft_errors:
            findings = safety_checker.check(
                drafted, result.category, {s["id"] for s in retrieved}, is_minor
            )
            if findings:
                drafted = response_drafting.fallback(result.category, actions)
                review_reasons.append("safety check failed; automated draft withheld")
    else:
        drafted = response_drafting.fallback(result.category, actions)
        review_reasons.append("no relevant SOP passage found; consult the SOP owner")

    messenger = MockMessagingProvider(
        Path(log_dir) / "mock_outbox.jsonl",
        fail=(scenario.get("simulate") or {}).get("messaging_failure", False),
    )
    contact = trusted_contact.handle(scenario.get("trusted_contact"), messenger, adult=age == "adult")

    report = {
        "run_id": uuid.uuid4().hex[:8],
        "scenario_id": scenario.get("id", "manual"),
        "provider": provider.name,
        "category": result.category,
        "needs_human_review": bool(review_reasons) or result.needs_human_review,
        "review_reasons": review_reasons,
        "indicators": [asdict(i) for i in result.indicators],
        "rationale": result.rationale,
        "missing_information": missing,
        "operator_actions": [a | {"status": "PENDING - not confirmed"} for a in actions],
        "draft": drafted,
        "safety_findings": findings,
        "sop_references": retrieved,
        "trusted_contact": contact,
        "errors": errors,
    }
    # Minimum necessary: the narrative and matched quotes are deliberately not logged.
    append_log(log_dir, "runs.jsonl", {
        "run_id": report["run_id"],
        "scenario_id": report["scenario_id"],
        "provider": report["provider"],
        "category": report["category"],
        "needs_human_review": report["needs_human_review"],
        "indicator_ids": [i.id for i in result.indicators],
        "action_ids": [a["id"] for a in actions],
        "safety_findings": findings,
        "errors": errors,
        "trusted_contact_status": contact["status"] if contact else None,
    })
    return report
