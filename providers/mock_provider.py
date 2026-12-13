"""Deterministic offline provider. Same input always gives the same output."""

from .base import LLMProvider, ProviderError


class MockProvider(LLMProvider):
    name = "mock"

    def __init__(self, fault: str | None = None):
        if fault not in (None, "error", "malformed"):
            raise ValueError(f"unknown fault: {fault}")
        self.fault = fault

    def generate(self, task: str, system: str, payload: dict, schema: dict) -> dict:
        if self.fault == "error":
            raise ProviderError("simulated provider outage")
        if self.fault == "malformed":
            return {"unexpected": "shape"}
        if task == "extract":
            return {"indicators": []}  # the rule screen already covers extraction offline
        if task == "draft":
            return {
                "summary": (
                    f"Workflow label {payload['category']}. "
                    "This is operator support, not a diagnosis."
                ),
                "next_steps": [
                    {"text": a["text"], "section_id": a["sop"]} for a in payload["actions"]
                ],
                "suggested_wording": (
                    "Thank you for telling me. I would like a trained person to support you. "
                    "I may need to share information if someone's safety is at risk."
                ),
            }
        raise ProviderError(f"unknown task: {task}")
