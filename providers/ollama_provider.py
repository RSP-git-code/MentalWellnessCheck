"""Local LLM through Ollama (https://ollama.com). Standard library only; no key, no cost."""

import json
import os
import urllib.error
import urllib.request

from .base import LLMProvider, ProviderError

DEFAULT_MODEL = "llama3.2:3b"
DEFAULT_URL = "http://127.0.0.1:11434"


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self, model: str | None = None, url: str | None = None, timeout: float = 300):
        self.model = model or os.environ.get("OLLAMA_MODEL") or DEFAULT_MODEL
        self.url = (url or os.environ.get("OLLAMA_URL") or DEFAULT_URL).rstrip("/")
        self.timeout = timeout

    def generate(self, task: str, system: str, payload: dict, schema: dict) -> dict:
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(payload, sort_keys=True)},
            ],
            "format": schema,
            "stream": False,
            # num_ctx: the default window can silently cut off the SOP sections.
            "options": {"temperature": 0, "seed": 1, "num_ctx": 8192},
        }
        request = urllib.request.Request(
            f"{self.url}/api/chat", json.dumps(body).encode(), {"content-type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                reply = json.load(response)
            if reply.get("done_reason") == "length":
                raise ProviderError("model stopped early: length")
            return json.loads(reply["message"]["content"])
        except urllib.error.HTTPError as exc:
            raise ProviderError(f"Ollama error {exc.code}; is '{self.model}' pulled?") from exc
        except OSError as exc:
            raise ProviderError("could not reach Ollama; is it running?") from exc
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            raise ProviderError("model returned invalid JSON") from exc
