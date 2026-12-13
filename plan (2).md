# Mental Wellness Crisis Response SOP Pipeline — Project Plan

**Assessment:** Pipeline & Agents — Applied AI / Python Engineering Internship  
**Deadline:** Monday, 14 December 2026, 11:59 PM IST  
**Implementation:** Python + LLM provider + deterministic mock provider  
**Operating principle:** This is an operator-support system, not a diagnostic tool, therapist, or autonomous emergency-response service.

---

## 1. Project objective

Build a runnable pipeline that accepts **synthetic mental-wellness scenarios**, identifies relevant information, applies a documented and conservative triage rubric, retrieves the applicable SOP guidance, drafts operator-facing next steps, and checks the result for safety and completeness.

The system must keep a trained human operator responsible for decisions and actions. It must not diagnose a person, promise confidentiality without explaining its limits, or claim that a referral or contact has been completed unless the relevant action is confirmed.

## 2. Scope and boundaries

### In scope

- CLI for entering or loading synthetic scenarios.
- Structured intake and risk-indicator extraction.
- Transparent, deterministic triage rules with an `uncertain / needs-human-review` outcome.
- SOP retrieval with traceable source references.
- Operator-facing response drafting.
- Safety/compliance checks before producing the final report.
- LLM provider and deterministic mock provider.
- Synthetic test cases and automated tests.
- Operator manual, developer manual, README, and AI interaction logs.
- Optional friendly mascot interface.
- Optional consent-based trusted-contact assistance demonstrated with a mock messaging provider.

### Out of scope

- Clinical diagnosis, therapy, or treatment recommendations.
- Replacing a counsellor, clinician, emergency service, or trained operator.
- Autonomous decisions to notify family, friends, college staff, or authorities.
- Silent access to a person's contacts, messages, location, or other personal data.
- Real patient/student data in development, tests, demonstrations, or submission.
- Claiming that an emergency contact or trusted person has responded when that has not been verified.

## 3. Proposed user journey

1. Operator starts the CLI and selects a synthetic scenario or enters a new one.
2. Intake component extracts only the information needed for the SOP workflow.
3. Triage component applies the documented rubric and records the indicators behind its result.
4. If information is ambiguous, conflicting, or potentially urgent, the workflow flags human review rather than guessing.
5. SOP retrieval finds relevant chapters and source passages.
6. Response drafting prepares practical next steps for the operator.
7. Safety checker looks for missing escalation guidance, unsupported claims, privacy problems, and unsafe wording.
8. CLI displays a structured report, including the triage rationale, SOP references, operator actions, and review flags.
9. Operator records the action taken. The system does not assume that a suggested action was completed.

## 4. Architecture and component responsibilities

### Pipeline components

| Component | Responsibility | Important constraint |
|---|---|---|
| Intake Agent | Extract scenario facts and missing information | Do not invent details |
| Triage Engine | Apply a documented rule-based rubric | Rules determine the category; LLM does not independently decide risk |
| SOP Retrieval Agent | Retrieve relevant SOP guidance and source references | Return traceable citations |
| Response Drafting Agent | Draft operator-facing next steps | Human review required |
| Safety / Compliance Checker | Check omissions, unsafe advice, privacy, and unsupported claims | Fail closed or request review when uncertain |
| Workflow Orchestrator | Run components in order and preserve state | Log decisions and errors |

Use LangGraph only if it makes the workflow and state transitions clearer. A simple Python orchestration layer is acceptable if it is more reliable and easier to finish within the deadline.

### High-level flow

```text
Synthetic Scenario
       |
       v
Intake and Validation
       |
       v
Deterministic Triage Rules -----> Human Review Flag (when uncertain/urgent)
       |
       v
SOP Retrieval + Source References
       |
       v
Operator Response Draft
       |
       v
Safety / Compliance Check
       |
       v
Structured Operator Report
       |
       v
Human operator decides and records action
```

## 5. Triage rubric design

Create a small, explicit rubric in `sop/rubric.json`. Define the categories, indicators, required operator actions, and conditions that trigger human review.

Proposed category labels:

- `ROUTINE_SUPPORT`: distress is described without indicators of immediate danger.
- `ELEVATED_CONCERN`: persistent or worsening distress, or relevant warning signs that warrant prompt human follow-up.
- `URGENT_HUMAN_REVIEW`: possible immediate danger, explicit safety concern, or insufficient/ambiguous information where delay could be unsafe.
- `INSUFFICIENT_INFORMATION`: not enough information to apply the rubric safely.

These are project workflow labels, not clinical diagnoses or validated clinical risk levels. The rubric must cite authoritative sources where it makes legal, regulatory, or operational claims. Do not invent clinical thresholds. For uncertain cases, route to a trained human rather than forcing a category.

## 6. SOP manual chapter plan

1. **Intake, consent, and privacy**
   - Purpose and limits of the service.
   - Minimum necessary information.
   - Confidentiality and its limits.
   - Consent and documentation.

2. **Initial conversation and information gathering**
   - Respectful, non-judgmental communication.
   - Clarifying questions.
   - Distinguishing known facts from assumptions.
   - When to involve a trained person.

3. **Urgent safety concerns**
   - Immediate human handover.
   - Do not leave a potentially unsafe situation to an automated chatbot.
   - Follow locally approved emergency procedures.
   - Do not rely on a trusted contact message as the only response.

4. **Referral and escalation**
   - Internal escalation roles.
   - Qualified professional support.
   - Emergency and crisis-support resources.
   - Recording whether a referral was offered, accepted, and completed.

5. **Follow-up, handover, and recordkeeping**
   - Minimum necessary records.
   - Clear handover notes.
   - Follow-up ownership and status.
   - Retention and access rules to be confirmed by the organization.

The operator manual should explain how to use the system and what to do when it flags a case. The developer manual should explain architecture, setup, configuration, testing, and limitations.

## 7. Mascot companion (optional feature)

Add a friendly mascot chatbot as a front end only if the core pipeline is complete.

Possible functions:
- Welcome the user and explain the tool's limits.
- Offer a simple mood check-in.
- Provide approved, low-risk grounding or support information from the SOP.
- Offer a route to a human counsellor or operator.
- Explain how to request trusted-contact assistance.

Guardrails:
- Clearly identify itself as AI.
- Never claim to be a therapist or emergency service.
- Never diagnose or independently assign a clinical risk level.
- If a safety concern appears, stop ordinary companion flows and direct the person to human support using the approved SOP.
- Do not store conversations beyond what the documented workflow requires.

## 8. Trusted-contact assistance (optional, mock-only demonstration)

Purpose: help a person reach someone they choose and trust. This is **not** an automatic alert system.

Proposed flow:
1. The user explicitly asks for help contacting someone.
2. The system explains what information would be shared and with whom.
3. The user chooses the contact and reviews the exact message.
4. The user confirms before any message is sent.
5. The system records the action status accurately.
6. If the person does not respond, the workflow does not treat that as a completed safety check.

Implementation for the assessment:
- Use a `MockMessagingProvider` that records the proposed message locally and returns a deterministic mock result.
- Do not request Google People API access or real contact permissions for the assessment.
- Do not send real messages.
- Do not include sensitive mental-health details in the sample message unless the user explicitly chooses that wording.
- For urgent concerns, human escalation and emergency procedures take priority.

A future real integration would require a separate privacy, consent, security, and organizational approval review. Google People API can help access contacts with user authorization, but it does not itself send messages; a separate messaging service would be needed.

## 9. Technology choices

| Area | Proposed choice |
|---|---|
| Language | Python |
| CLI | `argparse` or a small interactive CLI |
| Workflow | Plain Python orchestration; LangGraph if useful |
| LLM | One selected provider behind a common interface |
| Offline execution | Deterministic mock provider |
| Data format | JSON |
| SOP retrieval | Local chapter files; lightweight keyword retrieval initially |
| Tests | `pytest` |
| Configuration | Environment variables and `.env.example` |
| Logs | Structured local logs with synthetic data only |

Keep provider-specific code isolated so the mock provider and LLM provider expose the same interface.

## 10. Suggested repository structure

```text
mental_wellness_pipeline/
├── agents/
│   ├── intake.py
│   ├── sop_retrieval.py
│   ├── response_drafting.py
│   └── safety_checker.py
├── triage/
│   ├── engine.py
│   └── rubric.json
├── providers/
│   ├── base.py
│   ├── llm_provider.py
│   ├── mock_provider.py
│   └── mock_messaging_provider.py
├── pipeline/
│   └── workflow.py
├── sop/
│   ├── chapters/
│   │   ├── 01_intake_privacy.md
│   │   ├── 02_initial_conversation.md
│   │   ├── 03_urgent_safety.md
│   │   ├── 04_referral_escalation.md
│   │   └── 05_follow_up_records.md
│   └── sources.json
├── scenarios/
│   └── synthetic_cases.json
├── tests/
├── ai_interaction_log/
├── docs/
│   ├── operator_manual.md
│   └── developer_manual.md
├── main.py
├── requirements.txt
├── .env.example
└── README.md
```

The mascot UI can be added in a separate `ui/` directory after the CLI and pipeline work end to end.

## 11. Synthetic test scenarios

Create fictional cases only. Include at least:

1. Academic pressure and temporary stress, with no stated safety concern.
2. Persistent distress and isolation requiring human follow-up.
3. Ambiguous statements where the system must ask for clarification or request human review.
4. Explicit urgent safety concern requiring immediate human escalation under the SOP.
5. Missing or contradictory information.
6. Provider failure or malformed LLM output.
7. SOP retrieval returning no relevant passage.
8. Trusted-contact request where consent is given.
9. Trusted-contact request where consent is declined.
10. Mock messaging provider failure.

For every case, test both the expected workflow behavior and what the system must **not** do.

## 12. Source and evidence requirements

Use authoritative sources for every legal, regulatory, or operational claim. Prefer official legislation, government health agencies, and recognized public-health organizations.

For every source, record:
- Exact title.
- Issuing authority.
- Publication date or version, where available.
- Exact section, provision, page, or paragraph.
- URL.
- Access date.
- The specific claim supported by that source.

Do not cite a general homepage when a specific provision or page is available. Do not present project design choices as legal requirements. Verify all source details before submission.

## 13. Three-day execution schedule

### Day 1 — Design and evidence
- Finalize architecture and component responsibilities.
- Write the five SOP chapter outlines.
- Research and record authoritative sources.
- Define the deterministic rubric and synthetic scenarios.
- Create repository structure and provider interfaces.

**Day 1 deliverable:** design document, source register, rubric, scenario set, runnable CLI skeleton.

### Day 2 — Core implementation
- Implement intake validation.
- Implement deterministic triage.
- Implement SOP retrieval.
- Implement response drafting and safety checks.
- Implement LLM and mock providers.
- Connect the workflow and produce a structured CLI report.
- Add the mock trusted-contact flow only if core functionality is stable.

**Day 2 deliverable:** end-to-end pipeline running in both mock mode and configured LLM mode.

### Day 3 — Verification and submission
- Add and run automated tests.
- Test provider failures, ambiguous cases, and urgent escalation behavior.
- Complete operator and developer manuals.
- Write README and setup instructions.
- Verify a clean mock-mode run without credentials.
- Export AI conversation transcripts to `ai_interaction_log/`.
- Prepare required shareable chat links.
- Check that no real personal data, secrets, or API keys are included.
- Create and inspect the final submission archive.

**Day 3 deliverable:** complete runnable codebase, manuals, tests, logs, and submission package.

## 14. Acceptance checklist

- [ ] Project runs from documented setup instructions.
- [ ] Mock mode works without credentials.
- [ ] LLM mode is configurable through environment variables.
- [ ] Triage is deterministic and its rationale is visible.
- [ ] Ambiguous cases are sent for human review.
- [ ] SOP outputs include traceable source references.
- [ ] Safety checker catches missing or unsafe content in test cases.
- [ ] No diagnosis or autonomous emergency decision is made.
- [ ] Trusted-contact demo requires explicit consent and uses mock messaging only.
- [ ] All test data is synthetic.
- [ ] Operator manual is complete.
- [ ] Developer manual is complete.
- [ ] README includes installation, configuration, CLI usage, and limitations.
- [ ] AI interaction transcripts and shareable links are included as required.
- [ ] No secrets, credentials, or real personal information are submitted.

## 15. Scope-control decision

**Build first:** CLI, deterministic triage, SOP retrieval, response drafting, safety checks, mock provider, tests, and manuals.

**Build only if time remains:** mascot companion and mock trusted-contact assistance.

Do not let optional UI or external integrations delay the core assessment requirements. A small, tested, transparent system is stronger than a large system with unverified safety behavior.
