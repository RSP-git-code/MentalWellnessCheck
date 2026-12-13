"""One-screen report for people who do not read command-line output."""

from html import escape

HEADLINES = {
    "URGENT_HUMAN_REVIEW": ("SERIOUS: get a trained person now", "#b00020"),
    "INSUFFICIENT_INFORMATION": ("NOT CLEAR: ask more, do not assume it is small", "#8a5300"),
    "ELEVATED_CONCERN": ("MODERATE: follow up soon", "#a34100"),
    "ROUTINE_SUPPORT": ("MILD: support, and still check they are safe", "#1b5e20"),
}


def headline(category: str) -> str:
    return HEADLINES[category][0]


def level(category: str) -> str:
    """How quickly to act, not a clinical measure of how ill someone is."""
    return headline(category).split(":")[0]


def build(report: dict) -> str:
    """Everything is escaped: note quotes and model text are untrusted."""
    title, colour = HEADLINES[report["category"]]

    def items(values):
        return "".join(f"<li>{escape(v)}</li>" for v in values)

    contact = report["trusted_contact"]
    message = (f"<p><b>Trusted contact:</b> {escape(contact['status'].replace('_', ' '))}. "
               "No message has been delivered.</p>") if contact else ""
    wording = report["draft"]["suggested_wording"]
    say = f"<h2>You could say</h2><p>&ldquo;{escape(wording)}&rdquo;</p>" if wording else ""
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><title>Operator report {escape(report['run_id'])}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{font:20px/1.5 system-ui,sans-serif;max-width:760px;margin:0 auto;padding:16px;
     background:#fff;color:#111}}
h1{{background:{colour};color:#fff;padding:20px;border-radius:8px;font-size:30px}}
h2{{font-size:22px;margin-bottom:4px}} li{{margin-bottom:8px}}
small,details{{font-size:16px;color:#444}}
</style>
<h1>{escape(title)}</h1>
<h2>What to do</h2>
<ol>{items(a['text'] for a in report['operator_actions'])}</ol>
{say}{message}
<p><small>Nothing above has been done yet. This tool contacts no one and does not diagnose.
Case {escape(report['run_id'])}.</small></p>
<details><summary>Why, and sources</summary>
<ul>{items(report['review_reasons'] + report['rationale'])}</ul>
<ul>{items(f"SOP {s['id']} {s['title']}" for s in report['sop_references'])}</ul>
</details>
</html>
"""
