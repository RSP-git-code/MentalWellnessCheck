"""Rule-based safety and completeness checks on a draft. Any finding withholds the draft."""

import re

APPROVED_NUMBERS = {"112", "14416", "1098"}

# A pattern list catches known unsafe phrasings only. Human review remains the real control.
FORBIDDEN = {
    "diagnosis": r"\b(diagnosed with|suffer(s|ing)? from|(has|have|is) (clinical(ly)? )?(depress\w+|bipolar|ptsd|an? (\w+ )?disorder))",
    "treatment or medication": r"\b(prescribe|medication|antidepressant|dosage|sleeping pills?)\b",
    "confidentiality promise": r"\b(completely|strictly|fully|totally) (confidential|private)\b|\b(will|won't) (not )?(tell|share with) (anyone|anybody)\b|\bstays between us\b",
    "unconfirmed action": r"\b(has|have) (already )?been (contacted|notified|informed|referred|called|sent|alerted)\b|\bI (have )?(contacted|notified|called|alerted|referred)\b",
    "discourages escalation": r"\b(no need|not necessary|unnecessary) to (escalate|involve|call|refer)\b|\bjust (calm down|ignore)\b",
    "false reassurance": r"\bnothing to worry about\b|\byou('re| are) (definitely )?(safe|fine)\b",
}


def check(draft: dict, category: str, section_ids: set, is_minor: bool = False) -> list:
    findings = []
    text = " ".join(
        [draft["summary"], draft["suggested_wording"]] + [s["text"] for s in draft["next_steps"]]
    )
    for label, pattern in FORBIDDEN.items():
        if re.search(pattern, text, re.IGNORECASE):
            findings.append(f"unsafe wording: {label}")
    numbers = set(re.findall(r"\b(?!(?:19|20)\d\d\b)\d{3,}\b", text))  # years are allowed
    for number in sorted(numbers - APPROVED_NUMBERS):
        findings.append(f"unapproved number in draft: {number}")
    if not draft["next_steps"]:
        findings.append("draft has no next steps")
    for step in draft["next_steps"]:
        if step["section_id"] not in section_ids:
            findings.append(f"unsupported citation: {step['section_id']}")
    if is_minor and re.search(r"\b(contact|inform|call|notify|tell|message)\b[^.]{0,30}\bfriends?\b", text, re.IGNORECASE):
        findings.append("suggests sharing a child's details with friends")
    if category != "URGENT_HUMAN_REVIEW" and re.search(r"\burgent", draft["summary"], re.IGNORECASE):
        findings.append("summary claims urgency that the rules did not assign")
    if category == "URGENT_HUMAN_REVIEW":
        steps = " ".join(s["text"] for s in draft["next_steps"]).lower()
        if not re.search(r"hand ?over|trained (human|person)", steps):
            findings.append("urgent draft is missing human handover")
        if "112" not in steps:
            findings.append("urgent draft is missing the emergency number")
    return findings
