"""Render the exported Markdown transcripts as chat bubbles (one .html beside each .md)."""

import re
from html import escape
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent.parent / "ai_interaction_log"
SPEAKERS = {"## User": "user", "## AI": "ai", "## Message received mid-task": "user"}
STYLE = """body{font:16px/1.5 system-ui,sans-serif;background:#eef1f5;color:#111;margin:0}
main{max-width:860px;margin:auto;padding:16px;display:flex;flex-direction:column;gap:10px}
.b{max-width:80%;padding:10px 14px;border-radius:16px;white-space:pre-wrap;overflow-wrap:anywhere}
.user{align-self:flex-end;background:#1d6ff2;color:#fff;border-bottom-right-radius:4px}
.ai{align-self:flex-start;background:#fff;border-bottom-left-radius:4px}
.who{font-size:12px;font-weight:700;opacity:.7;display:block}
details{align-self:flex-start;max-width:80%;font-size:13px;color:#555}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#fff;padding:8px;border-radius:8px;
max-height:300px;overflow:auto}
code{background:rgba(127,127,127,.18);padding:0 3px;border-radius:3px}"""


def parse(markdown: str) -> list:
    """Return (kind, title, text) items; kind is "user", "ai" or "tool"."""
    lines = markdown.splitlines()
    items, speaker, buffer, i = [], None, [], 0

    def flush():
        text = "\n".join(buffer).strip()
        if speaker and text:
            items.append((speaker, "", text))
        buffer.clear()

    while i < len(lines):
        line = lines[i]
        if line == "<details>" and i + 3 < len(lines) and lines[i + 1].startswith("<summary>"):
            flush()
            title = re.sub(r"</?summary>", "", lines[i + 1])
            fence = lines[i + 3].removesuffix("text")
            end = i + 4
            while end < len(lines) and lines[end] != fence:
                end += 1
            items.append(("tool", title, "\n".join(lines[i + 4:end])))
            i = end + 1
            while i < len(lines) and lines[i] in ("", "</details>"):
                i += 1
            continue
        if line in SPEAKERS:
            flush()
            speaker = SPEAKERS[line]
        else:
            buffer.append(line)
        i += 1
    flush()
    return items


def _inline(text: str) -> str:
    text = escape(text)  # escape first: transcripts contain untrusted page text
    text = re.sub(r"\*\*([^*\n]+)\*\*", r"<b>\1</b>", text)
    return re.sub(r"`([^`\n]+)`", r"<code>\1</code>", text)


def render(markdown: str, title: str) -> str:
    parts = []
    for kind, summary, text in parse(markdown):
        if kind == "tool":
            parts.append(f"<details><summary>{escape(summary)}</summary>"
                         f"<pre>{escape(text)}</pre></details>")
        else:
            name = "User" if kind == "user" else "AI"
            parts.append(f'<div class="b {kind}"><span class="who">{name}</span>'
                         f"{_inline(text)}</div>")
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{escape(title)}</title>'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<style>{STYLE}</style><main>{''.join(parts)}</main></html>")


def main() -> int:
    for source in sorted(LOG_DIR.glob("claude_code_*.md")):
        target = source.with_suffix(".html")
        target.write_text(render(source.read_text(encoding="utf-8"), source.stem), encoding="utf-8")
        print(f"Wrote ai_interaction_log/{target.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
