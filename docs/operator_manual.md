# Operator Manual

## What this tool does
It reads a fictional scenario, suggests a workflow category, shows the matching SOP sections and drafts next steps. **You** decide and act. It does not diagnose, contact anyone, or know whether an action happened.

## Before you start
Use only fictional scenarios. The tool rejects emails and long numbers, but it cannot recognise names, so checking is your job.

## Running a case
1. `python main.py list`
2. `python main.py run --case SC-02`, or `python main.py new` to enter one.
3. Read the report from the top: category, review reasons, evidence, actions, draft, references.

## What to do by category

| Category | Meaning | Your action |
|---|---|---|
| `URGENT_HUMAN_REVIEW` | Possible immediate danger or unclear safety statement | Hand over to a trained person now. Immediate danger: call 112. Offer Tele-MANAS 14416 as well, not instead. |
| `ELEVATED_CONCERN` | Persistent or worsening distress | Arrange prompt follow-up, ask about safety, offer referral, name an owner. |
| `ROUTINE_SUPPORT` | Time-limited stress, no safety indicator matched. **This does not mean there is no risk.** | First confirm there is no safety concern, then listen, share resources, say how to return. |
| `INSUFFICIENT_INFORMATION` | The rubric cannot be applied | Ask clarifying questions. Do not assume safety. |

The summary page and queue show them in plain words:

| Shown as | Category |
|---|---|
| SERIOUS | `URGENT_HUMAN_REVIEW` |
| MODERATE | `ELEVATED_CONCERN` |
| MILD | `ROUTINE_SUPPORT` |
| NOT CLEAR | `INSUFFICIENT_INFORMATION` (may be serious) |

These are workflow labels, not clinical risk levels. **If your judgement says the case is more serious than the label, follow your judgement and escalate.**

## When a case is flagged for review

| Message | What it means | Do |
|---|---|---|
| `extraction failed` / `drafting failed` | The AI model was unavailable or returned bad output | Use the rubric actions and read the note yourself |
| `safety check failed` | The draft was withheld | Use the rubric actions; report the finding to the maintainer |
| `no relevant SOP passage found` | Retrieval returned nothing | Consult the SOP chapters and their owner |
| `missing information` | Age group or consent unknown | Find out before recording or sharing |
| `may be negated` | A safety word appeared after "no", "not" or similar | Read the sentence and ask the person |

## Children and young people (under 18)
Enter the age group as `minor`. A trained person leads. Do not assume a parent is the right person to call: check privately that the adult is safe for the child. For an orphan, go to the legal guardian, care institution or child protection service. If an adult may be the cause, do not inform them. Child Helpline 1098; 112 in immediate danger. Never share a child's details with friends.

## Trusted contact
Adults only: nothing is recorded as sent if the age is `minor` or `unknown`. Use only when the person asks. Tell them what will be shared and with whom, show the exact message, and get their confirmation. This version **sends nothing**; it records the message in `logs/mock_outbox.jsonl`. No delivery or reply is ever confirmed, and contacting someone is not a safety check.

## Which case first
`python main.py queue` lists waiting cases: urgent, then unclear, then elevated, then routine; minors first within each. Start at the top. Lower cases can wait while you handle higher ones, but waiting does not mean safe: check the whole list in every shift, and move a case up yourself if your judgement says so. Response times must be set by your organisation.

## Recording actions
Actions show as `PENDING` until you record them:

`python main.py record --run-id <id> --action <action id> --status offered|accepted|declined|completed|not_done`

A referral that was offered is not completed. Record each step separately.

## Following up
Run `python main.py checkin` after each contact. Record whether you reached the person, how they seem to you (your observation, not a clinical rating) and the next contact date. Not reaching someone, or finding them worse, moves the case to the top: act on your emergency procedure if there is any sign of danger. Close a case only when you have reached the person, they seem better and you have recorded what was done. A closed case can be reopened by a new check-in. Reminders are not sent; check the dates yourself.

## Records and privacy
`logs/` holds category, indicator ids, flags and recorded actions, not the narrative. Your organisation must set access and retention rules.
