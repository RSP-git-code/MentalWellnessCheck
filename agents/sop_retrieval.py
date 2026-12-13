"""Retrieve SOP sections: rubric-required sections first, then keyword matches."""

import json
import re
from pathlib import Path

SOP_DIR = Path(__file__).resolve().parent.parent / "sop"

_HEADING = re.compile(r"^## (\d+\.\d+) (.+)$")
_SOURCE_REF = re.compile(r"\[(S-[A-Z0-9-]+)\]")


def load_sections(chapters_dir: Path = SOP_DIR / "chapters") -> dict:
    sections = {}
    for path in sorted(Path(chapters_dir).glob("*.md")):
        current = None
        for line in path.read_text(encoding="utf-8").splitlines():
            heading = _HEADING.match(line)
            if heading:
                current = heading.group(1)
                sections[current] = {
                    "id": current,
                    "title": heading.group(2),
                    "file": path.name,
                    "text": "",
                    "tags": [],
                }
            elif current and line.startswith("Tags:"):
                sections[current]["tags"] = [t.strip() for t in line[5:].split(",")]
            elif current:
                sections[current]["text"] += line + "\n"
    return sections


def load_sources(path: Path = SOP_DIR / "sources.json") -> dict:
    return {s["id"]: s for s in json.loads(Path(path).read_text(encoding="utf-8"))["sources"]}


def retrieve(category: str, indicator_ids: list, rubric: dict, sections: dict,
             sources: dict, extra_limit: int = 2, must_include: list = ()) -> list:
    spec = rubric["categories"][category]
    # Every section cited by a required action must be retrieved too.
    required = list(dict.fromkeys(spec["required_sections"] + [a["sop"] for a in spec["actions"]]
                                  + list(must_include)))
    chosen = [sections[s] for s in required if s in sections]
    wanted = set(indicator_ids)
    scored = sorted(
        ((len(wanted & set(s["tags"])), s["id"]) for s in sections.values()
         if s["id"] not in required),
        key=lambda pair: (-pair[0], pair[1]),
    )
    chosen += [sections[sid] for score, sid in scored[:extra_limit] if score > 0]
    return [
        {
            "id": s["id"],
            "title": s["title"],
            "file": s["file"],
            "text": s["text"].strip(),
            "sources": [sources[r] for r in dict.fromkeys(_SOURCE_REF.findall(s["text"]))],
        }
        for s in chosen
    ]
