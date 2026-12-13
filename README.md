# Mental Wellness Crisis Response SOP Pipeline

## Introduction

The Mental Wellness Crisis Response SOP Pipeline is an operator-support tool for working through **synthetic mental-wellness scenarios**. It combines structured intake, rule-based triage, SOP retrieval, response drafting and safety checks to help an operator review a case and identify possible next steps.

> **Responsible use:** This is not a diagnostic tool, therapist or emergency service. It has no clinical validation and must not be used with real people. A human must review every case and make every decision. Use synthetic data only.

## Project overview

The pipeline follows a human-reviewed workflow:

1. **Intake** – load a supplied synthetic scenario or enter a new one.
2. **Triage** – apply the deterministic rubric to identify the workflow category and relevant indicators.
3. **SOP retrieval** – retrieve relevant sections from the project's five SOP chapters.
4. **Drafting** – prepare operator-facing possible next steps.
5. **Safety checking** – check the draft for known unsafe phrasing; replace a failed draft with fixed rubric actions.
6. **Human review and follow-up** – place cases in a review queue, record actions and track check-ins.

The repository includes 18 synthetic scenarios covering students, children, workers, unemployed people, parents, farmers and older people.

## Start here: project documentation

The links below open files included in this repository. Open the README from the project root so the relative links resolve correctly.

| If you want to… | Open |
|---|---|
| Learn how to operate the tool and interpret its output | [Operator manual](docs/operator_manual.md) |
| Understand the architecture, design decisions, providers and limitations | [Developer manual](docs/developer_manual.md) |
| Review the AI-assisted development record | [Claude Code interaction log](ai_interaction_log/Claude_Code_Logs.md) |
| Read the project plan | [Project plan](<plan (2).md>) |
| See the manual testing approach, feedback and recorded runs | [Testing and feedback index](my_testandfeedback/README.md) |
| Inspect a saved manual test report | [Run 63944494](my_testandfeedback/run_63944494.txt) · [Run f16ee6bf](my_testandfeedback/run_f16ee6bf.txt) |

## Methodology and safety design

- **Deterministic triage:** the rubric and triage engine determine the initial category; the language model does not make the triage decision.
- **Constrained model assistance:** a model may add indicators only when it provides a supporting quote from the note. It cannot remove indicators identified by the rules.
- **Safety fallback:** a draft that fails the safety check is replaced with fixed rubric actions.
- **Human oversight:** every case requires human review. The queue prioritises urgent, unclear, elevated and routine cases, with minors first within each level.
- **Graceful fallback:** if a model is unavailable, the pipeline can still produce a rule-based report and indicate what failed.

These safeguards do not eliminate the limitations described in [Limitations and responsible use](#limitations-and-responsible-use). The detailed rationale is in the [developer manual](docs/developer_manual.md).

## Setup

### Requirements

- Python 3.10 or newer.
- Mock mode: no API credentials and no additional packages required.
- Automated tests and Anthropic provider: install dependencies using `requirements.txt`.
- Ollama mode: install [Ollama](https://ollama.com) separately.

### Prepare the environment

Run commands from the project directory (the folder containing `main.py`). An optional virtual environment keeps dependencies isolated.

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The dependency installation is needed for the test suite and Anthropic provider. Mock mode can be run directly with Python. The example environment settings are in [.env.example](.env.example); the application does not automatically load `.env` files, as noted in that file.

## Run the pipeline

### 1. Mock mode (recommended first run)

```bash
python main.py list
python main.py run --case SC-04
python main.py run --all
python main.py new
```

Add `--json` to `run` or `new` to print the full report as JSON. On Windows, use [`run_mock.bat`](run_mock.bat).

### 2. Local LLM mode (Ollama)

Install [Ollama](https://ollama.com), then:

```bash
ollama pull llama3.2:3b
python main.py run --case SC-02 --provider ollama
```

No API key is needed; the model runs locally. Ollama is optional. On Windows, use [`run_ollama.bat`](run_ollama.bat).

### 3. Anthropic provider

Install dependencies, then authenticate using the configured Anthropic CLI or an API key:

```bash
pip install -r requirements.txt
ant auth login            # or set ANTHROPIC_API_KEY
python main.py run --case SC-02 --provider anthropic
```

This mode sends the synthetic narrative to the Anthropic API. Use synthetic data only. On Windows, [`run_llm.bat`](run_llm.bat) is the provided launcher. Configuration names and provider details are documented in the [developer manual](docs/developer_manual.md) and [.env.example](.env.example).

## Reports and operator workflow

### Browser summary page

Add `--page` to `run --case` or `new` to open a one-screen browser summary. The report is written to `logs/last_report.html` and overwritten on each run; it may contain short quotes from the note. The Windows launchers enable this automatically.

### Review queue

```bash
python main.py queue
```

The queue lists cases that still need human review in this order: urgent, unclear, elevated and routine. Minors appear first within each level. See the [operator manual](docs/operator_manual.md) for how to interpret categories and act on review flags.

### Follow-up check-ins

```bash
python main.py checkin
```

Or provide the details directly:

```bash
python main.py checkin --run-id <id> --reached yes --state same --next 2026-12-16
```

A case marked “not reached” or “worse” returns to the top. A case closes only when the person was reached, seems better and an action was recorded. See [operator manual – Following up](docs/operator_manual.md#following-up).

### Record an action

```bash
python main.py record --run-id <id> --action handover --status completed
```

The full action statuses and workflow guidance are in the [operator manual](docs/operator_manual.md#recording-actions).

## Tests and test evidence

Install dependencies and run:

```bash
pip install -r requirements.txt
python -m pytest
```

The test suite is in [`tests/`](tests/), with coverage for the CLI/provider modes, pipeline, review queue, summary and export behaviour. The [developer manual](docs/developer_manual.md#testing) describes the test scope.

### Recorded test and packaging output

The following output was recorded on Windows on 13 December 2026:

```text
> .venv\Scripts\python -m pytest -q
.......................................................................
71 passed in 10.41s

> .venv\Scripts\python scripts\make_submission.py
Wrote submission.zip (59 files)
WARNING: transcript names or share links still say _add_
WARNING: sop/sources.json has an unverified source
```

These warnings describe items still open at the time of the recorded run; they are not represented as resolved. Manual test notes and outputs are in [`my_testandfeedback/`](my_testandfeedback/README.md). Existing run records are in [`logs/runs.jsonl`](logs/runs.jsonl) and [`my_testandfeedback/run_log.jsonl`](my_testandfeedback/run_log.jsonl).

## Repository guide

| Folder / file | What it contains | Useful links |
|---|---|---|
| `main.py` | Command-line entry point | [Open main.py](main.py) |
| `agents/` | Intake, SOP retrieval, response drafting and safety checking | [Intake](agents/intake.py) · [SOP retrieval](agents/sop_retrieval.py) · [Drafting](agents/response_drafting.py) · [Safety checker](agents/safety_checker.py) |
| `triage/` | Deterministic triage engine and rubric | [Engine](triage/engine.py) · [Rubric](triage/rubric.json) |
| `pipeline/` | Workflow orchestration, review queue, summary page and trusted-contact flow | [Workflow](pipeline/workflow.py) · [Review queue](pipeline/review_queue.py) · [Summary page](pipeline/summary_page.py) · [Trusted contact](pipeline/trusted_contact.py) |
| `providers/` | Mock, Ollama, Anthropic and mock messaging provider interfaces | [Provider files](providers/) |
| `scenarios/` | Synthetic input cases | [Synthetic scenarios](scenarios/synthetic_cases.json) |
| `sop/` | SOP chapters and source register | See [SOP chapters](#sop-chapters-and-sources) below |
| `docs/` | User/operator and developer documentation | [Operator manual](docs/operator_manual.md) · [Developer manual](docs/developer_manual.md) |
| `tests/` | Automated tests | [Test directory](tests/) |
| `my_testandfeedback/` | Manual test outputs and feedback | [Testing index](my_testandfeedback/README.md) |
| `ai_interaction_log/` | AI-assisted development interaction record | [Claude Code log](ai_interaction_log/Claude_Code_Logs.md) |
| `logs/` | Runtime records | [Run log](logs/runs.jsonl) |
| `scripts/` | Transcript and submission utilities | [Submission builder](scripts/make_submission.py) · [Transcript export](scripts/export_transcript.py) · [Chat view](scripts/chat_view.py) |

## SOP chapters and sources

The SOP retrieval material is organised into five chapters:

1. [Intake and privacy](sop/chapters/01_intake_privacy.md)
2. [Initial conversation](sop/chapters/02_initial_conversation.md)
3. [Urgent safety](sop/chapters/03_urgent_safety.md)
4. [Referral and escalation](sop/chapters/04_referral_escalation.md)
5. [Follow-up and records](sop/chapters/05_follow_up_records.md)

The source register is [`sop/sources.json`](sop/sources.json). It records the sources and verification status used by the project; entries marked `verified: false` remain unverified. The chapter folder also contains a [chapter-format note](sop/chapters/README.txt).

## Limitations and responsible use

- Keyword screening is English-only and may miss paraphrases. A missed safety statement can be labelled routine if stress words are present; every case therefore requires human review.
- Negation is not interpreted: for example, “no thoughts of suicide” may still be escalated.
- The safety checker matches known unsafe phrasings only.
- Legal content assumes India and is not legal advice. The 112 and 1098 Child Helpline sources are marked unverified in the source register.
- LLM mode was tested against a local stand-in server; no test calls the real API.
- The optional mascot interface described in the project plan has not been built.
- The system has no clinical validation and is not for use with real people.

## AI-use disclosure

AI-assisted development activity is documented in the [Claude Code interaction log](ai_interaction_log/Claude_Code_Logs.md). The log is provided as a project record; it should be read alongside the source code, tests and manuals rather than treated as proof that a feature works.
