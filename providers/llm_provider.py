"""Claude provider (official `anthropic` SDK). Imported only when LLM mode is selected."""

import json
import os

from .base import LLMProvider, ProviderError

DEFAULT_MODEL = "claude-opus-5-5"


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, model: str | None = None, client=None):
        try:
            import anthropic
        except ImportError as exc:
            raise ProviderError("LLM mode needs: pip install anthropic") from exc
        self._anthropic = anthropic
        self.model = model or os.environ.get("MW_MODEL") or DEFAULT_MODEL
        # The zero-argument client reads ANTHROPIC_API_KEY or an `ant auth login` profile.
        self.client = client or anthropic.Anthropic(timeout=60.0)

    def generate(self, task: str, system: str, payload: dict, schema: dict) -> dict:
        anthropic = self._anthropic
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                system=system,
                messages=[{"role": "user", "content": json.dumps(payload, sort_keys=True)}],
                output_config={
                    "effort": "medium",
                    "format": {"type": "json_schema", "schema": schema},
                },
                # On a safety decline the API retries on a fallback model in the same call.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.AuthenticationError as exc:
            raise ProviderError("authentication failed; check your credentials") from exc
        except anthropic.RateLimitError as exc:
            raise ProviderError("rate limited") from exc
        except anthropic.APIStatusError as exc:
            raise ProviderError(f"API error {exc.status_code}") from exc
        except anthropic.APIConnectionError as exc:
            raise ProviderError("could not reach the API") from exc
        except anthropic.AnthropicError as exc:
            raise ProviderError(f"SDK error: {type(exc).__name__}") from exc
        except TypeError as exc:  # raised by the SDK when no credential can be resolved
            raise ProviderError("no usable credentials or unsupported SDK version") from exc

        if response.stop_reason in ("refusal", "max_tokens"):
            raise ProviderError(f"model stopped early: {response.stop_reason}")
        text = "".join(b.text for b in response.content if b.type == "text")
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ProviderError("model returned invalid JSON") from exc
