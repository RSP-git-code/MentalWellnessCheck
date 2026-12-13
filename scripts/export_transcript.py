"""Turn Claude Code session files into readable Markdown in ai_interaction_log/.

Usage: python scripts/export_transcript.py [--redact WORD ...]
Removes the local user name, email addresses and API keys. Read the output before submitting.
"""

import argparse
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}")
KEY = re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}")
REMINDER = re.compile(r"<system-reminder[^>]*>.*?</system-reminder[^>]*>", re.DOTALL)


def session_dir() -> Path:
    name = re.sub(r"[^A-Za-z0-9]", "-", str(ROOT))
    base = Path.home() / ".claude" / "projects"
    for folder in base.iterdir():
        if folder.name.lower() == name.lower():
            return folder
    raise SystemExit(f"No Claude Code sessions found for this project under {base}")


def redact(text: str, words: list) -> str:
    text = KEY.sub("[API KEY REMOVED]", EMAIL.sub("[EMAIL REMOVED]", text))
    for word in words:
        text = re.sub(re.escape(word), "[USER]", text, flags=re.IGNORECASE)
    return text


def block(title: str, body: str) -> str:
    fence = "~~~~"
    while fence in body:
        fence += "~"
    size = len(body.splitlines())
    # Folded in Markdown preview; the full text stays in the file.
    return (f"<details>\n<summary>{title} ({size} lines, click to open)</summary>\n\n"
            f"{fence}text\n{body}\n{fence}\n\n</details>\n")


def plain(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", f"[{b.get('type')}]") for b in content or [])


def convert(path: Path) -> list:
    parts = []
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        attachment = entry.get("attachment") or {}
        if attachment.get("type") == "queued_command":  # messages sent while the AI was working
            text = REMINDER.sub("", plain(attachment.get("prompt"))).strip()
            if text:
                parts.append(f"## Message received mid-task\n\n{text}\n")
            continue
        role = entry.get("type")
        if role not in ("user", "assistant") or entry.get("isMeta"):
            continue
        content = entry["message"]["content"]
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        for item in content:
            if item["type"] == "text":
                text = REMINDER.sub("", item["text"]).strip()
                if text:
                    parts.append(f"## {'User' if role == 'user' else 'AI'}\n\n{text}\n")
            elif item["type"] == "tool_use":
                body = json.dumps(item["input"], indent=2, ensure_ascii=False)
                parts.append(block(f"AI used tool: {item['name']}", body))
            elif item["type"] == "tool_result":
                body = REMINDER.sub("", plain(item.get("content"))).strip()
                parts.append(block("Tool result", body))
    return parts


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--redact", nargs="*", default=[], help="extra words to remove")
    args = parser.parse_args(argv)
    words = [w for w in [Path.home().name, os.environ.get("USERNAME"), *args.redact]
             if w and len(w) > 2]
    words.sort(key=len, reverse=True)
    folder, out = session_dir(), ROOT / "ai_interaction_log"
    for path in sorted(folder.rglob("*.jsonl")):
        parts = convert(path)
        if not parts:
            continue
        header = (f"# Claude Code transcript: {path.stem}\n\nExported from the local session file. "
                  "Omitted: hidden reasoning, harness metadata and system reminders. "
                  "Redacted: user name, email addresses, API keys.\n\n")
        target = out / f"claude_code_{path.stem[:16]}.md"
        target.write_text(redact(header + "\n".join(parts), words), encoding="utf-8")
        print(f"Wrote {target.relative_to(ROOT)} ({target.stat().st_size // 1024} KB)")
    print("Read these files before submitting.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
