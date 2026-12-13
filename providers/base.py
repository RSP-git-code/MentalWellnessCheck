"""Common interface for the mock and LLM providers."""

from abc import ABC, abstractmethod


class ProviderError(Exception):
    """Any provider failure: network, auth, refusal, truncation or malformed output."""


class LLMProvider(ABC):
    name = "base"

    @abstractmethod
    def generate(self, task: str, system: str, payload: dict, schema: dict) -> dict:
        """Return a JSON object for `task` ("extract" or "draft") that follows `schema`."""
