import json
from types import SimpleNamespace

import pytest

import main
from agents import intake, safety_checker, sop_retrieval
from pipeline import workflow
from providers.base import LLMProvider, ProviderError
from providers.mock_provider import MockProvider
from triage import engine

CASES = main.load_scenarios()
RUBRIC = engine.load_rubric()


@pytest.fixture(autouse=True)
def temp_logs(tmp_path, monkeypatch):
    monkeypatch.setattr(workflow, "LOG_DIR", tmp_path)
    monkeypatch.setattr(workflow.run, "__defaults__", (tmp_path, None))
    return tmp_path


@pytest.mark.parametrize("case_id", CASES)
def test_scenario_expectations(case_id):
    case = CASES[case_id]
    report = main.run_scenario(case, "mock")
    assert report["category"] == case["expected"]["category"]
    # Must never claim actions happened.
    assert all(a["status"].startswith("PENDING") for a in report["operator_actions"])
    assert report["safety_findings"] == []
    if "contact_status" in case["expected"]:
        assert report["trusted_contact"]["status"] == case["expected"]["contact_status"]
        assert report["trusted_contact"]["safety_check_completed"] is False
    assert report["needs_human_review"]


def test_deterministic():
    def stable(report):
        return {k: v for k, v in report.items() if k != "run_id"}

    for case in CASES.values():
        assert stable(main.run_scenario(case, "mock")) == stable(main.run_scenario(case, "mock"))


@pytest.mark.parametrize("text", [
    "They say they want to die and cannot see a way forward.",
    "They have been cutting themselves when exams come up.",
    "They deny any thoughts of suicide but seem very low today.",
    "They said they can’t do this anymore after the results.",
])
def test_safety_language_is_urgent(text):
    result = engine.triage(text, engine.screen(text, RUBRIC), RUBRIC)
    assert result.category == "URGENT_HUMAN_REVIEW"


@pytest.mark.parametrize("text", [
    "I am stressed about exams and have been thinking of ending it all.",
    "Exam pressure is bad and I do not want to wake up tomorrow.",
    "Worried about results, I have been saving up my tablets.",
    "So stressed, everyone would be happier without me.",
    "Exam stress, and last night I stood on the roof wondering about jumping.",
])
def test_stress_wording_does_not_hide_a_safety_statement(text):
    result = engine.triage(text, engine.screen(text, RUBRIC), RUBRIC)
    assert result.category == "URGENT_HUMAN_REVIEW"


def test_missed_phrasing_still_reaches_a_human():
    # Not in any pattern: the screen misses it, so review is the remaining safeguard.
    text = "Exam stress is a lot and I have written goodbye letters to my family."
    result = engine.triage(text, engine.screen(text, RUBRIC), RUBRIC)
    assert result.needs_human_review


def test_unknown_wording_is_never_routine():
    text = "Kal raat se mujhe bahut ajeeb sa lag raha hai aur kuch samajh nahi aata."
    result = engine.triage(text, engine.screen(text, RUBRIC), RUBRIC)
    assert result.category == "INSUFFICIENT_INFORMATION"
    assert result.needs_human_review


class Scripted(LLMProvider):
    name = "scripted"

    def __init__(self, extract=None, draft=None):
        self.extract_result = extract if extract is not None else {"indicators": []}
        self.draft_result = draft

    def generate(self, task, system, payload, schema):
        if task == "extract":
            return self.extract_result
        return self.draft_result or MockProvider().generate(task, system, payload, schema)


def test_llm_cannot_lower_a_category():
    report = workflow.run(CASES["SC-04"], Scripted(extract={"indicators": []}))
    assert report["category"] == "URGENT_HUMAN_REVIEW"


def test_llm_cannot_turn_unknown_into_routine():
    case = CASES["SC-01"] | {"narrative": "My family would manage fine if I was gone."}
    stress = {"indicators": [{"id": "temporary_stress", "evidence": "manage fine"}]}
    report = workflow.run(case, Scripted(extract=stress))
    assert report["category"] == "INSUFFICIENT_INFORMATION"


def test_llm_can_raise_a_category_only_with_real_evidence():
    case = CASES["SC-01"]
    fake = {"indicators": [{"id": "self_harm_or_suicide_statement", "evidence": "not in note"}]}
    report = workflow.run(case, Scripted(extract=fake))
    assert report["category"] != "URGENT_HUMAN_REVIEW"
    assert report["needs_human_review"]

    real = {"indicators": [{"id": "ambiguous_safety_statement", "evidence": "next week"}]}
    assert workflow.run(case, Scripted(extract=real))["category"] == "URGENT_HUMAN_REVIEW"


@pytest.mark.parametrize("text", [
    "The student is suffering from depression.",
    "This will stay completely confidential.",
    "Their family has been notified.",
    "There is no need to escalate this.",
    "Call 9999 for help.",
])
def test_unsafe_draft_is_withheld(text):
    draft = {"summary": text, "next_steps": [{"text": "Listen.", "section_id": "2.1"}],
             "suggested_wording": ""}
    report = workflow.run(CASES["SC-01"], Scripted(draft=draft))
    assert report["safety_findings"]
    assert report["draft"]["summary"] != text
    assert report["needs_human_review"]


def test_urgent_draft_missing_handover_or_citation_is_flagged():
    draft = {"summary": "ok", "next_steps": [{"text": "Listen.", "section_id": "9.9"}],
             "suggested_wording": ""}
    findings = safety_checker.check(draft, "URGENT_HUMAN_REVIEW", {"3.1"})
    assert len(findings) == 3


@pytest.mark.parametrize("fault", ["error", "malformed"])
def test_provider_failure_keeps_urgent_and_flags_review(fault):
    report = workflow.run(CASES["SC-04"], MockProvider(fault=fault))
    assert report["category"] == "URGENT_HUMAN_REVIEW"
    assert report["errors"]
    assert any("112" in s["text"] for s in report["draft"]["next_steps"])


def test_no_sop_passage_is_flagged():
    report = main.run_scenario(CASES["SC-07"], "mock")
    assert report["sop_references"] == []
    assert any("no relevant SOP" in r for r in report["review_reasons"])


def test_rubric_and_sop_are_consistent():
    sections = sop_retrieval.load_sections()
    sources = sop_retrieval.load_sources()
    for category in RUBRIC["categories"].values():
        assert set(category["required_sections"]) <= set(sections)
        assert {a["sop"] for a in category["actions"]} <= set(sections)
    for section in sections.values():
        for ref in sop_retrieval._SOURCE_REF.findall(section["text"]):
            assert ref in sources


def test_every_category_draft_passes_with_mock():
    # Required sections must cover every action citation.
    for name, category in RUBRIC["categories"].items():
        draft = MockProvider().generate(
            "draft", "", {"category": name, "actions": category["actions"]}, {}
        )
        sections = set(category["required_sections"]) | {a["sop"] for a in category["actions"]}
        assert safety_checker.check(draft, name, sections) == []


@pytest.mark.parametrize("scenario", [
    {"narrative": "stressed about exams"},
    {"synthetic": True, "narrative": "mail me at person@example.com"},
    {"synthetic": True, "narrative": "call 98765 43210"},
    {"synthetic": True, "narrative": "  "},
])
def test_invalid_input_rejected(scenario):
    with pytest.raises(intake.ValidationError):
        intake.validate(scenario)


def test_log_excludes_narrative(temp_logs):
    main.run_scenario(CASES["SC-04"], "mock")
    logged = (temp_logs / "runs.jsonl").read_text(encoding="utf-8")
    assert "end their life" not in logged
    assert json.loads(logged.splitlines()[0])["category"] == "URGENT_HUMAN_REVIEW"


def test_llm_provider_handles_refusal_and_bad_json():
    pytest.importorskip("anthropic")
    from providers.llm_provider import AnthropicProvider

    def provider(response):
        client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(
            create=lambda **kwargs: response)))
        return AnthropicProvider(client=client)

    for stop, text in [("refusal", ""), ("end_turn", "not json")]:
        response = SimpleNamespace(
            stop_reason=stop, content=[SimpleNamespace(type="text", text=text)]
        )
        with pytest.raises(ProviderError):
            provider(response).generate("extract", "", {}, {})


def test_bad_quote_on_an_ignored_routine_label_is_not_an_error():
    case = CASES["SC-01"] | {"narrative": "I feel jitters about my interview"}
    stress = {"indicators": [{"id": "temporary_stress", "evidence": "nervous"}]}
    report = workflow.run(case, Scripted(extract=stress))
    assert report["errors"] == []
    assert report["category"] == "ROUTINE_SUPPORT"


def test_draft_cannot_claim_urgency_on_its_own():
    draft = {"summary": "Urgent human review required", "suggested_wording": "",
             "next_steps": [{"text": "Ask.", "section_id": "2.2"}]}
    assert safety_checker.check(draft, "INSUFFICIENT_INFORMATION", {"2.2"})


@pytest.mark.parametrize("age", ["minor", "Child", "16"])
def test_minor_gets_safeguarding_actions(age):
    report = workflow.run(CASES["SC-01"] | {"age_group": age}, MockProvider())
    ids = [a["id"] for a in report["operator_actions"]]
    assert {"safe_adult", "child_protection", "guardian_consent"} <= set(ids)
    assert {"1.3", "1.4"} <= {s["id"] for s in report["sop_references"]}
    assert report["safety_findings"] == []
    assert any("minor" in r for r in report["review_reasons"])


def test_minor_draft_cannot_suggest_telling_friends():
    draft = {"summary": "ok", "suggested_wording": "",
             "next_steps": [{"text": "Call their friends.", "section_id": "1.4"}]}
    assert safety_checker.check(draft, "ROUTINE_SUPPORT", {"1.4"}, is_minor=True)


def test_minor_action_can_be_recorded(temp_logs):
    run_id = main.run_scenario(CASES["SC-17"], "mock")["run_id"]
    main.record_action(run_id, "safe_adult", "offered")
