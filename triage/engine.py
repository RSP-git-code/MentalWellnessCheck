"""Deterministic, rule-based triage. No LLM call happens in this module."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

RUBRIC_PATH = Path(__file__).with_name("rubric.json")

# Highest first. INSUFFICIENT_INFORMATION is not a rank: it applies when nothing matched.
PRECEDENCE = ["URGENT_HUMAN_REVIEW", "ELEVATED_CONCERN", "ROUTINE_SUPPORT"]

_NEGATION = re.compile(r"\b(no|not|never|denies|denied|without|don't|doesn't)\b[^.!?;]{0,40}$")


@dataclass
class Indicator:
    id: str
    evidence: str
    source: str  # "rule" or "llm"
    possibly_negated: bool = False


@dataclass
class TriageResult:
    category: str
    needs_human_review: bool
    indicators: list = field(default_factory=list)
    rationale: list = field(default_factory=list)


def load_rubric(path: Path = RUBRIC_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def normalise(text: str) -> str:
    return " ".join(text.replace("’", "'").lower().split())


def screen(narrative: str, rubric: dict) -> list:
    """Keyword screen. Negated mentions still count; they are only labelled for the operator."""
    text = normalise(narrative)
    found = []
    for indicator_id, spec in rubric["indicators"].items():
        for pattern in spec["patterns"]:
            match = re.search(rf"\b(?:{pattern})\b", text)
            if match:
                negated = bool(_NEGATION.search(text[: match.start()]))
                found.append(Indicator(indicator_id, match.group(0), "rule", negated))
                break
    return found


def triage(narrative: str, indicators: list, rubric: dict, degraded: bool = False) -> TriageResult:
    """Map indicators to a category. `degraded` means LLM extraction failed."""
    levels = {rubric["indicators"][i.id]["level"] for i in indicators}
    rationale = [
        f"{i.id}: '{i.evidence}' ({i.source})"
        + (" [may be negated - a human must read the context]" if i.possibly_negated else "")
        for i in indicators
    ]
    category = next((c for c in PRECEDENCE if c in levels), "INSUFFICIENT_INFORMATION")

    too_short = len(narrative.split()) < rubric["min_words"]
    if category == "INSUFFICIENT_INFORMATION":
        rationale.append("No rubric indicator matched, so no category can be assigned safely.")
    elif category == "ROUTINE_SUPPORT" and (too_short or degraded):
        category = "INSUFFICIENT_INFORMATION"
        rationale.append(
            "Routine support is not assigned on very short input or when extraction failed."
        )

    review = rubric["categories"][category]["human_review"] or degraded
    if "ELEVATED_CONCERN" in levels and "ROUTINE_SUPPORT" in levels:
        rationale.append("Mixed signals: the higher category was applied.")
    return TriageResult(category, review, indicators, rationale)
