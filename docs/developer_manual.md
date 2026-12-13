# Developer Manual

## Setup and configuration

Needs Python 3.10 or newer. Mock mode has no dependencies.

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
```

| Setting | Purpose |
|---|---|
| `--provider mock\|ollama\|anthropic` | Provider for a run (default `mock`) |
| `ANTHROPIC_API_KEY` | LLM mode credential (or `ant auth login`) |
| `MW_MODEL` | Optional Claude model override |
| `OLLAMA_MODEL`, `OLLAMA_URL` | Defaults: `llama3.2:3b`, `http://127.0.0.1:11434` |

Logs go to `logs/`. Build the submission archive with `python scripts/make_submission.py`.

## Flow

```text
scenario -> intake (validate, keyword screen + provider extraction)
         -> triage (rules only)
         -> SOP retrieval -> draft (provider) -> safety check
         -> trusted contact (optional, mock) -> report + log
```

`pipeline/workflow.py` calls each step in order and collects review reasons.

## Design decisions

| Decision | Reason |
|---|---|
| Plain Python, no LangGraph | The flow is linear; a graph adds a dependency without making it clearer |
| Model can add indicators, never remove them | A model error cannot lower a category |
| Model indicators need a verbatim quote | Blocks invented evidence; an unsupported one triggers review |
| No match means `INSUFFICIENT_INFORMATION` | Unknown wording must never read as routine |
| Every category requires human review | A keyword screen cannot show that risk is absent |
| Negation not interpreted | Keyword negation detection is unreliable; over-escalating is the safer error |
| Operator actions come from the rubric | Required steps do not depend on model output |
| Failed safety check replaces the whole draft | Fail closed |
| Retrieval is rubric-required sections plus tag matches | Predictable and testable for five chapters |
| Narrative not logged | Data minimisation |
| Life events (job loss, bereavement, debt and others) raise the category to `ELEVATED_CONCERN` | They are a reason for follow-up, not a diagnosis (design choice informed by S-WHO-DEP) |
| Minors get extra actions, and the tool sends no trusted-contact message unless the age is `adult` | A child's consent alone is not enough, and a parent may not be safe |
| Review queue ranks unclear cases above elevated ones | A missed urgent statement usually lands in unclear |
| India jurisdiction | Assumed from the assessment's IST deadline; change `sop/` for elsewhere |

## Components and roles

| Component | File |
|---|---|
| Intake agent | `agents/intake.py` |
| Triage engine | `triage/engine.py`, `triage/rubric.json` |
| SOP retrieval agent | `agents/sop_retrieval.py` |
| Response drafting agent | `agents/response_drafting.py` |
| Safety / compliance checker | `agents/safety_checker.py` |
| Orchestrator | `pipeline/workflow.py` |

## Providers
`LLMProvider.generate(task, system, payload, schema) -> dict`, task `extract` or `draft`. Failures raise `ProviderError`.

- `OllamaProvider`: local model, standard library HTTP, schema-constrained JSON. Failures become `ProviderError`.
- `MockProvider`: deterministic; `fault="error"` or `"malformed"` simulates failures.
- `AnthropicProvider`: structured JSON output, default `claude-opus-5-5` (`MW_MODEL` overrides), server-side refusal fallback enabled. Refusal, truncation and invalid JSON become `ProviderError`.

## Observed local model results (13 Dec 2026)

Extraction only, on five sentences the keyword screen missed and three harmless ones, run once on a CPU-only laptop. Too small to be an accuracy figure.

| Model | Clearly worrying sentences raised to urgent (of 2) | Notes |
|---|---|---|
| `llama3.2:3b` (default) | 1 | Raised one money worry to urgent; rejected quotes on several inputs |
| `qwen3:4b` (thinking off) | 0 | Fewer errors; raised three other sentences to elevated |

The two were "my family would manage fine if I was gone" and "what is even the use anymore". Neither model is a reliable risk detector. A full run of one case took about 2 minutes with `llama3.2:3b`.

## Extending
- **Indicator:** add to `rubric.json` with `level`, `description`, regex `patterns`.
- **SOP section:** `## n.m Title`, then `Tags:`, then text citing `[S-ID]`.
- **Source:** add to `sop/sources.json`; set `verified` to false until you have read the text.
- **Provider:** subclass `LLMProvider` and add it in `main.make_provider`.

## Scenario `simulate` keys
`provider_fault` (`error`, `malformed`), `empty_retrieval`, `messaging_failure`. A provider fault forces the mock provider so failures are reproducible.

## Testing
`python -m pytest` covers all 18 scenarios, determinism, escalation language, provider failure, unsafe drafts, input validation and log contents. The Claude provider is tested with a stub client only; no test calls the network.

## Known limitations
English-only regex screen; phrase-list safety checker that does not verify that a cited section supports a step; no authentication or access control; JSONL logs are not tamper-evident; no clinical validation.
