"""Build submission.zip and report anything that still needs attention."""

import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".github", ".vscode", ".venv", "venv", "__pycache__", ".pytest_cache", "logs"}
SECRET = re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}")


def files() -> list:
    result = []
    for path in sorted(ROOT.rglob("*")):
        relative = path.relative_to(ROOT)
        if (path.is_file() and not SKIP_DIRS & set(relative.parts)
                and path.suffix != ".zip" and path.name != ".env"):
            result.append(relative)
    return result


def main() -> int:
    included = files()
    warnings = []
    for relative in included:
        text = (ROOT / relative).read_text(encoding="utf-8", errors="ignore")
        if SECRET.search(text):
            print(f"STOPPED: possible API key in {relative}")
            return 1
        if relative.parts[0] != "tests" and EMAIL.search(text):
            warnings.append(f"email address in {relative.as_posix()}")
    logs = [f for f in included if f.parts[0] == "ai_interaction_log" and f.name != "README.md"]
    if not logs:
        warnings.append("no AI transcripts in ai_interaction_log/")
    readme = ROOT / "ai_interaction_log" / "README.md"
    if "_add_" in readme.read_text(encoding="utf-8"):
        warnings.append("transcript names or share links still say _add_")
    if '"verified": false' in (ROOT / "sop" / "sources.json").read_text(encoding="utf-8"):
        warnings.append("sop/sources.json has an unverified source")

    with zipfile.ZipFile(ROOT / "submission.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for relative in included:
            archive.write(ROOT / relative, relative.as_posix())
    print(f"Wrote submission.zip ({len(included)} files)")
    for warning in warnings:
        print(f"WARNING: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
