"""Order logged cases for human review. Nothing is ever dropped from the queue."""

import json
from datetime import date
from pathlib import Path

from .summary_page import level
from .workflow import append_log

# Unclear cases rank above elevated ones: a missed urgent statement lands there.
ORDER = ["URGENT_HUMAN_REVIEW", "INSUFFICIENT_INFORMATION", "ELEVATED_CONCERN", "ROUTINE_SUPPORT"]


def _read(path: Path) -> list:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


STATES = ["better", "same", "worse", "unsure"]
STATUS_ORDER = ["NEEDS ATTENTION", "WAITING", "FOLLOW-UP OPEN", "CLOSED"]


def _status(started: bool, last: dict | None) -> str:
    if last:
        if last["closed"]:
            return "CLOSED"
        if not last["reached"] or last["state"] == "worse":
            return "NEEDS ATTENTION"
        return "FOLLOW-UP OPEN"
    return "FOLLOW-UP OPEN" if started else "WAITING"


def check_in(log_dir: Path, run_id: str, reached: bool, state: str,
             next_contact: str | None = None, close: bool = False) -> None:
    """Record a follow-up. Raises ValueError for anything that would overstate safety."""
    log_dir = Path(log_dir)
    if run_id not in {r["run_id"] for r in _read(log_dir / "runs.jsonl")}:
        raise ValueError(f"unknown run id: {run_id}")
    if state not in STATES:
        raise ValueError(f"state must be one of: {', '.join(STATES)}")
    if not reached:
        state = "unsure"  # nothing can be said about someone who was not reached
    if next_contact:
        date.fromisoformat(next_contact)
    if close:
        if not (reached and state == "better"):
            raise ValueError("close only when the person was reached and seems better")
        actions = _read(log_dir / "actions.jsonl")
        if not any(a["run_id"] == run_id and a["status"] != "not_done" for a in actions):
            raise ValueError("record what was done before closing this case")
    elif not next_contact:
        raise ValueError("an open case needs a next contact date (YYYY-MM-DD)")
    append_log(log_dir, "checkins.jsonl", {
        "run_id": run_id, "reached": reached, "state": state,
        "next_contact": None if close else next_contact, "closed": close,
    })


def build(log_dir: Path) -> list:
    """Cases needing attention first; then by category, minors first, oldest first."""
    log_dir = Path(log_dir)
    started = {a["run_id"] for a in _read(log_dir / "actions.jsonl") if a["status"] != "not_done"}
    latest = {c["run_id"]: c for c in _read(log_dir / "checkins.jsonl")}
    cases = [
        {
            "run_id": run["run_id"],
            "time": run["time"],
            "category": run["category"],
            "minor": "safe_adult" in run.get("action_ids", []),
            "status": _status(run["run_id"] in started, latest.get(run["run_id"])),
            "last": latest.get(run["run_id"]),
        }
        for run in _read(log_dir / "runs.jsonl")
    ]
    return sorted(cases, key=lambda c: (
        STATUS_ORDER.index(c["status"]), ORDER.index(c["category"]), not c["minor"], c["time"]))


def render(cases: list) -> str:
    if not cases:
        return "No cases yet."
    lines = ["REVIEW QUEUE (top first). Waiting is not the same as safe."]
    for number, case in enumerate(cases, 1):
        lines.append(
            f"{number:>3}. {case['run_id']}  {level(case['category']):<10}{case['category']:<25}"
            f"{'MINOR  ' if case['minor'] else '       '}"
            f"{case['status']:<16}{case['time'][:16]} UTC"
        )
        last = case["last"]
        if last:
            seen = f"reached, seems {last['state']}" if last["reached"] else "NOT reached"
            due = f", next contact {last['next_contact']}" if last["next_contact"] else ""
            lines.append(f"       last check-in {last['time'][:10]}: {seen}{due}")
    return "\n".join(lines)
