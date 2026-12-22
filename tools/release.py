"""Set the version for a release in every file that carries it.

    python tools/release.py 0.1.4 [--date 2026-12-31] [--check]

Sets the new version in pyproject.toml, src/igel_mcp/__init__.py, server.json
and uv.lock, and turns the "Unreleased" section of CHANGELOG.md into the
section of that version, with the date. Either every file changes or none.
--check shows what would change and writes nothing.

It does not commit, tag or push. After it: read the changelog section, run the
tests, commit, then tag v<version> and push the tag. The tag starts the Windows
package and the upload to PyPI and the MCP Registry.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = re.compile(r"\d+\.\d+\.\d+")
UNRELEASED = re.compile(r"^## \[Unreleased\][^\n]*\n(.*?)(?=^## \[|\Z)", re.MULTILINE | re.DOTALL)


class ReleaseError(Exception):
    """The release cannot be prepared, the message says why."""


def read(path: Path) -> str:
    with open(path, encoding="utf-8", newline="") as f:   # keep the line ends as they are
        return f.read()


def write(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def swap(text: str, pattern: str, replacement: str, places: int, name: str) -> str:
    changed, found = re.subn(pattern, replacement, text, flags=re.MULTILINE)
    if found != places:
        raise ReleaseError(f"{name}: expected the current version in {places} place(s), found {found}")
    return changed


def current_version(root: Path) -> str:
    match = re.search(r'^version = "([^"]+)"$', read(root / "pyproject.toml"), re.MULTILINE)
    if not match or not VERSION.fullmatch(match.group(1)):
        raise ReleaseError("pyproject.toml: no version like 0.1.3 found")
    return match.group(1)


def plan(root: Path, new: str, day: str) -> dict[Path, str]:
    """The new text of every file, or a ReleaseError. Writes nothing."""
    if not VERSION.fullmatch(new):
        raise ReleaseError(f"'{new}' is not a version like 0.1.4")
    try:
        datetime.date.fromisoformat(day)
    except ValueError:
        raise ReleaseError(f"'{day}' is not a date like 2026-12-31") from None
    old = current_version(root)
    if tuple(map(int, new.split("."))) <= tuple(map(int, old.split("."))):
        raise ReleaseError(f"{new} is not higher than the current version {old}")
    was = re.escape(old)
    out: dict[Path, str] = {}

    path = root / "pyproject.toml"
    out[path] = swap(read(path), rf'^version = "{was}"$', f'version = "{new}"', 1, "pyproject.toml")

    path = root / "src" / "igel_mcp" / "__init__.py"
    out[path] = swap(read(path), rf'^__version__ = "{was}"$', f'__version__ = "{new}"', 1, "__init__.py")

    path = root / "server.json"
    text = read(path)
    server = json.loads(text)
    carried = [server.get("version")] + [package.get("version") for package in server.get("packages", [])]
    if set(carried) != {old}:
        raise ReleaseError(f"server.json: carries {sorted(set(map(str, carried)))}, expected only {old}")
    out[path] = swap(text, rf'"version": "{was}"', f'"version": "{new}"', len(carried), "server.json")

    path = root / "uv.lock"
    out[path] = swap(read(path), rf'^(name = "igel-mcp"\nversion = "){was}"$', rf'\g<1>{new}"', 1, "uv.lock")

    path = root / "CHANGELOG.md"
    text = read(path)
    if re.search(rf"^## \[{re.escape(new)}\]", text, re.MULTILINE):
        raise ReleaseError(f"CHANGELOG.md: already has a section for {new}")
    notes = UNRELEASED.search(text)
    if not notes:
        raise ReleaseError("CHANGELOG.md: no '## [Unreleased]' section, write down what changed first")
    if not re.search(r"^- ", notes.group(1), re.MULTILINE):
        raise ReleaseError("CHANGELOG.md: the Unreleased section has no entry")
    out[path] = swap(text, r"^## \[Unreleased\][^\n]*$", f"## [{new}] - {day}", 1, "CHANGELOG.md")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Set the version for a release in every file that carries it.")
    parser.add_argument("version", help="the new version, like 0.1.4")
    parser.add_argument("--date", default=datetime.date.today().isoformat(),
                        help="release date for the changelog, default today")
    parser.add_argument("--check", action="store_true", help="show what would change, write nothing")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        old = current_version(args.root)
        files = plan(args.root, args.version, args.date)
    except (ReleaseError, OSError, json.JSONDecodeError) as exc:
        print(f"release: {exc}", file=sys.stderr)
        return 1
    if not args.check:
        for path, text in files.items():
            write(path, text)
    print(f"{'would set' if args.check else 'set'} {old} -> {args.version} in "
          + ", ".join(path.name for path in files))
    print(f"changelog section: ## [{args.version}] - {args.date}")
    if not args.check:
        print(f"next: read the changelog section, run the tests, commit, tag v{args.version}, push the tag")
    return 0


if __name__ == "__main__":
    sys.exit(main())
