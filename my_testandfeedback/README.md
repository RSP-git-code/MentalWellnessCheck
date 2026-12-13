# Human testing and feedback

Fictional Inputs run by me and  feedback provided to the AI later to make changes and verifying the output produced by the LLM and improving it with different ideas.

## What is in this folder
- `run_<id>.txt`: full report output. Earlier ones were copied from what the candidate pasted into the chat; later `.bat` runs are saved automatically.
- `run_log.jsonl`: log lines for two runs (input text is not logged).
- Screenshots, if added by the candidate.

## Runs

| Run | Input | Result at the time | Full output | What followed |
|---|---|---|---|---|
| `5af2e3cb` | Unemployment case (wording not kept) | Urgent | not saved | - |
| `63944494` | "i feel jitters about my interview" | Not clear; summary claimed urgency | saved | Fixed; re-run by the AI gave routine |
| `f16ee6bf` | Fictional anime pet octopus died; minor | Elevated; nothing child-specific | saved | Safeguards for minors added |
| `56536b50` | Wording not kept | Urgent | log line only | - |
| `4d826733` | "i am so tired i want to hibernate" | Elevated; draft withheld | log line only | Left as elevated |

## Feedback and changes

| Feedback | Change |
|---|---|
| Scenarios covered mostly students | Life-event indicators and scenarios for other groups |
| A child may be an orphan, or an adult may be the cause | Safe-adult steps for minors; no trusted-contact message unless adult |
| Serious cases must be reviewed first | Priority review queue |
| Need to know if the operator checked in and how the person is | Follow-up check-ins and case status |
| Output hard to read | Summary page, severity labels, chat-style transcript |
