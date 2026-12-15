"""Fails when the tree names things from a real environment: lab machines,
private addresses, device identifiers, personal folders. Run from the
repository root, CI runs it on every push.

The list holds the markers of the author's lab. It is a tripwire, not a full
list: look at tests, docs and pictures yourself before you publish.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

MARKERS = [
    r"vdilab", r"192\.168\.", r"\b10\.\d+\.\d+\.\d+\b", r"magasi\.me", r"ums-win\b", r"igelums", r"claude-ops",
    r"000C29", r"aveniq", r"Users[\\/]+robert", r"\bnuc\b",
]
#: files that may name a marker, with the reason
ALLOWED = {
    "tools/check_tree.py": "the list itself",
    "uv.lock": "package index data",
}
#: single lines that are fine: a field the IMI itself returns
ALLOWED_LINES = [
    re.compile(r"\b10\.(0|1|2)\.0\.\d+\b"),          # documentation examples such as 10.1.0.0/24
    re.compile(r"\d+\.\d+\.\d+\.\d+\+\d|version|Version"),   # version numbers that look like addresses
    re.compile(r"derby\w*-10\.\d+\.\d+\.\d+\.jar"),   # file names of the Derby client
    re.compile(r"\b10\.1\.0\.\d+\b"),                  # the example network of tests and placeholders
]
SKIP_SUFFIXES = {".png", ".ico", ".bmp", ".svg", ".zip"}

PATTERN = re.compile("|".join(MARKERS), re.IGNORECASE)


def files() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout
        names = [n for n in out.splitlines() if n]
    except (OSError, subprocess.CalledProcessError):
        names = []
    if not names:   # not a git checkout: walk the folder
        names = [str(p.as_posix()) for p in Path(".").rglob("*")
                 if p.is_file() and not any(part.startswith(".") and part != ".github" for part in p.parts)
                 and not {"build", "dist", "__pycache__"} & set(p.parts)]
    return [Path(n) for n in names]


def main() -> int:
    hits = []
    for path in files():
        if path.as_posix() in ALLOWED or path.suffix.lower() in SKIP_SUFFIXES or path.name == "fluent-ui.js":
            continue
        try:
            text = path.read_text("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if PATTERN.search(line) and not any(a.search(line) for a in ALLOWED_LINES):
                hits.append(f"{path.as_posix()}:{number}: {line.strip()[:120]}")
    # a picture nobody links to is a leftover: every file in docs/img is used in the README
    # (as docs/img/name) or in a page under docs (as img/name)
    readme = Path("README.md").read_text("utf-8") if Path("README.md").is_file() else ""
    pages = "\n".join(p.read_text("utf-8") for p in sorted(Path("docs").glob("*.md")))
    for path in files():
        name = path.as_posix()
        if name.startswith("docs/img/") and name not in readme and f"({name[5:]})" not in pages:
            hits.append(f"{name}: not used in README.md or docs/*.md")
    if hits:
        print("\n".join(hits))
        print(f"\n{len(hits)} line(s) name the lab or a real environment", file=sys.stderr)
        return 1
    print("tree check: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
