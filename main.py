"""Command-line interface. Run `python main.py --help`."""

import argparse
import json
import sys
import webbrowser
from pathlib import Path

from agents.intake import ValidationError
from pipeline import review_queue, summary_page, workflow
from providers.base import ProviderError
from providers.mock_provider import MockProvider

SCENARIOS = Path(__file__).parent / "scenarios" / "synthetic_cases.json"
TEST_DIR = Path(__file__).parent / "human_testandfeedback"


def load_scenarios() -> dict:
    cases = json.loads(SCENARIOS.read_text(encoding="utf-8"))["scenarios"]
    return {c["id"]: c for c in cases}


def make_provider(name: str, scenario: dict):
    fault = (scenario.get("simulate") or {}).get("provider_fault")
    if name == "mock" or fault:
        return MockProvider(fault=fault)
    if name == "ollama":
        from providers.ollama_provider import OllamaProvider

        return OllamaProvider()
    from providers.llm_provider import AnthropicProvider

    return AnthropicProvider()


def run_scenario(scenario: dict, provider_name: str) -> dict:
    provider = make_provider(provider_name, scenario)
    sections = {} if (scenario.get("simulate") or {}).get("empty_retrieval") else None
    return workflow.run(scenario, provider, sections=sections)


def render(report: dict) -> str:
    lines = [
        "=" * 72,
        f"OPERATOR REPORT  run {report['run_id']}  scenario {report['scenario_id']}"
        f"  provider {report['provider']}",
        "Operator support only. Not a diagnosis. You decide and act.",
        "=" * 72,
        f"CATEGORY: {report['category']}",
        f"HUMAN REVIEW: {'REQUIRED' if report['needs_human_review'] else 'not flagged'}",
    ]
    lines += [f"  - {r}" for r in report["review_reasons"]]
    lines += ["", "Why:"] + [f"  - {r}" for r in report["rationale"]]
    lines += ["", "Required actions:"]
    lines += [
        f"  [ ] {a['id']}: {a['text']} (SOP {a['sop']}) - {a['status']}"
        for a in report["operator_actions"]
    ]
    draft = report["draft"]
    lines += ["", "Draft (review before use):", f"  {draft['summary']}"]
    lines += [f"  * {s['text']} (SOP {s['section_id']})" for s in draft["next_steps"]]
    if draft["suggested_wording"]:
        lines.append(f"  Suggested wording: \"{draft['suggested_wording']}\"")
    if report["safety_findings"]:
        lines += ["", "Safety findings:"] + [f"  ! {f}" for f in report["safety_findings"]]
    lines += ["", "SOP references:"]
    for section in report["sop_references"]:
        lines.append(f"  SOP {section['id']} {section['title']} ({section['file']})")
        for s in section["sources"]:
            flag = "" if s["verified"] else " [NOT VERIFIED]"
            lines.append(f"      {s['id']}: {s['title']}, {s['provision']}{flag}")
            lines.append(f"      {s['url']}")
    if not report["sop_references"]:
        lines.append("  none found")
    contact = report["trusted_contact"]
    if contact:
        lines += [
            "",
            f"Trusted contact ({contact['contact']}): {contact['status']}",
            f"  Message: \"{contact['message']}\"",
            "  No delivery or response is confirmed. This is not a safety check.",
        ]
        if report["category"] == "URGENT_HUMAN_REVIEW":
            lines.append("  URGENT: human handover and emergency steps come before any message.")
    lines += ["", "=" * 72, f">>> {summary_page.headline(report['category'])}",
              f">>> First step: {report['operator_actions'][0]['text']}", "=" * 72]
    return "\n".join(lines)


def record_action(run_id: str, action: str, status: str) -> None:
    """Record an operator action, only for a run and action that exist."""
    log = workflow.LOG_DIR / "runs.jsonl"
    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    run = next((r for r in map(json.loads, lines) if r["run_id"] == run_id), None)
    if run is None:
        raise ValidationError(f"unknown run id: {run_id}")
    valid = run["action_ids"]
    if action not in valid:
        raise ValidationError(f"unknown action for this run; use one of: {', '.join(valid)}")
    workflow.append_log(workflow.LOG_DIR, "actions.jsonl",
                        {"run_id": run_id, "action": action, "status": status})


def save_test(scenario: dict, report: dict) -> None:
    """Keep the input and report of a hand-entered (fictional) test."""
    TEST_DIR.mkdir(exist_ok=True)
    text = f"Scenario description: {scenario['narrative']}\nAge group: {scenario['age_group']}\n\n"
    (TEST_DIR / f"run_{report['run_id']}.txt").write_text(text + render(report), encoding="utf-8")


def open_page(report: dict) -> None:
    path = workflow.LOG_DIR / "last_report.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(summary_page.build(report), encoding="utf-8")
    webbrowser.open(path.resolve().as_uri())


def ask_check_in(args) -> None:
    print(review_queue.render(review_queue.build(workflow.LOG_DIR)))
    args.run_id = input("Run id: ").strip()
    args.reached = "yes" if ask("Did you reach the person?") else "no"
    if args.reached == "yes":
        args.state = input("How do they seem (better/same/worse/unsure)? ").strip().lower()
        if args.state == "better":
            args.close = ask("Close this case?")
    if not args.close:
        args.next = input("Next contact date (YYYY-MM-DD): ").strip()


def ask(prompt: str) -> bool:
    return input(f"{prompt} [y/N] ").strip().lower() == "y"


def interactive_scenario() -> dict:
    if not ask("Confirm this scenario is fictional and contains no real personal data."):
        raise ValidationError("cancelled: only synthetic scenarios are allowed")
    scenario = {
        "id": "manual",
        "synthetic": True,
        "narrative": input("Scenario description: ").strip(),
        "age_group": input("Age group (adult/minor/unknown; minor means under 18): ").strip() or "unknown",
        "consent_to_record": input("Consent to record (given/declined/unknown): ").strip()
        or "unknown",
    }
    if ask("Did the person ask for help contacting someone?"):
        name = input("Fictional contact name: ").strip()
        consent = ask("Does the person consent to sharing a message with this contact?")
        from pipeline.trusted_contact import DEFAULT_MESSAGE

        message = input(f"Message [{DEFAULT_MESSAGE}]: ").strip() or DEFAULT_MESSAGE
        print(f"To: {name}\nMessage: {message}")
        scenario["trusted_contact"] = {
            "requested": True,
            "name": name,
            "consent": consent,
            "message": message,
            "confirmed_message": consent and ask("Person confirms this exact message?"),
        }
    return scenario


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Mental wellness SOP pipeline (synthetic data only)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="list synthetic scenarios")
    run = sub.add_parser("run", help="run a scenario")
    target = run.add_mutually_exclusive_group(required=True)
    target.add_argument("--case", help="scenario id, for example SC-01")
    target.add_argument("--all", action="store_true")
    new = sub.add_parser("new", help="enter a new synthetic scenario")
    for p in (run, new):
        p.add_argument("--provider", choices=["mock", "ollama", "anthropic"], default="mock")
        p.add_argument("--json", action="store_true", help="print the full report as JSON")
        p.add_argument("--page", action="store_true", help="also open a simple summary in the browser")
    sub.add_parser("queue", help="list logged cases, most serious first")
    checkin = sub.add_parser("checkin", help="record a follow-up (asks questions if run without options)")
    checkin.add_argument("--run-id")
    checkin.add_argument("--reached", choices=["yes", "no"])
    checkin.add_argument("--state", choices=review_queue.STATES, default="unsure")
    checkin.add_argument("--next", help="next contact date, YYYY-MM-DD")
    checkin.add_argument("--close", action="store_true")
    new.add_argument("--save-test", action="store_true",
                     help="save the input and report under human_testandfeedback/")
    record = sub.add_parser("record", help="record what the operator actually did")
    record.add_argument("--run-id", required=True)
    record.add_argument("--action", required=True, help="action id from the report")
    record.add_argument(
        "--status", required=True,
        choices=["offered", "accepted", "declined", "completed", "not_done"],
    )
    args = parser.parse_args(argv)

    if args.command == "list":
        for scenario in load_scenarios().values():
            print(f"{scenario['id']}  {scenario['title']}")
        return 0
    if args.command == "queue":
        print(review_queue.render(review_queue.build(workflow.LOG_DIR)))
        return 0

    if args.command == "checkin":
        try:
            if not args.run_id:
                ask_check_in(args)
            review_queue.check_in(workflow.LOG_DIR, args.run_id, args.reached == "yes",
                                  args.state, args.next, args.close)
        except ValueError as exc:
            print(f"Not recorded: {exc}", file=sys.stderr)
            return 1
        print("Recorded.")
        return 0

    try:
        if args.command == "record":
            record_action(args.run_id, args.action, args.status)
            print("Recorded.")
            return 0
        if args.command == "new":
            scenarios = [interactive_scenario()]
        elif args.all:
            scenarios = list(load_scenarios().values())
        else:
            cases = load_scenarios()
            if args.case not in cases:
                print(f"Unknown scenario: {args.case}", file=sys.stderr)
                return 2
            scenarios = [cases[args.case]]
        for scenario in scenarios:
            report = run_scenario(scenario, args.provider)
            print(json.dumps(report, indent=2) if args.json else render(report))
            if args.command == "new" and args.save_test:
                save_test(scenario, report)
            if args.page and len(scenarios) == 1:
                open_page(report)
    except (ValidationError, ProviderError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
