#!/usr/bin/env python3
"""Keep the committed PDFs in step with the HTML they are built from.

pdfs.lock (written by build.sh after each build, committed with the PDFs) records
the month shown as "Updated" and a sha256 of each PDF and each of its sources.
`check` fails if any of them no longer matches: a source changed without a
rebuild, or a PDF was swapped (say, one side picked in a merge conflict).

    python3 pdfs.py check   # CI (via build_site.sh) and `just fresh`
    python3 pdfs.py stamp   # build.sh, right after building the PDFs
"""
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = "pdfs.lock"
# each committed PDF -> the files it is built from
PDFS = {
    "JonoFinger_ResumePublic.pdf": ["index.html", "render.py", "build.sh"],
    "JonoFinger_PeerFeedback_Udemy2023.pdf": ["peer-feedback.html", "build.sh"],
}
# the "Updated" month only moves when the resume's content does
CONTENT = "index.html"


def tracked() -> list[str]:
    return sorted(set(PDFS) | {src for srcs in PDFS.values() for src in srcs})


def sha(root: Path, name: str) -> str | None:
    path = root / name
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def read_lock(root: Path) -> dict | None:
    path = root / LOCK
    return json.loads(path.read_text()) if path.exists() else None


def updated_month(root: Path = HERE, today: date | None = None) -> str:
    """'YYYY-MM' for the footer: the locked month, or this month if index.html changed since."""
    lock = read_lock(root)
    if lock and lock["files"].get(CONTENT) == sha(root, CONTENT):
        return lock["updated"]
    return f"{today or date.today():%Y-%m}"


def stamp(root: Path = HERE, today: date | None = None) -> None:
    lock = {"updated": updated_month(root, today), "files": {f: sha(root, f) for f in tracked()}}
    (root / LOCK).write_text(json.dumps(lock, indent=2) + "\n")


def check(root: Path = HERE) -> list[str]:
    """Problems found, empty if every PDF was built from the current sources."""
    lock = read_lock(root)
    if lock is None:
        return [f"{LOCK} is missing"]
    return [f"{f} changed since the PDFs were last built" for f in tracked()
            if lock["files"].get(f) != sha(root, f)]


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "stamp":
        stamp()
    elif cmd == "check":
        problems = check()
        for p in problems:
            print(f"FAIL: {p}", file=sys.stderr)
        if problems:
            sys.exit("Run 'just build' and commit the PDFs with pdfs.lock.")
        print("PDFs are up to date")
    else:
        sys.exit(__doc__)
