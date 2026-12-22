"""Build hook: the project description that PyPI shows.

PyPI renders README.md as the project page, but it does not resolve links that
are relative to the repository and it does not know GitHub's alert blocks. This
hook hands hatchling a copy with absolute links to the release tag. README.md
itself stays as it is.
"""

from __future__ import annotations

import re
from pathlib import Path

try:
    from hatchling.metadata.plugin.interface import MetadataHookInterface
except ImportError:  # the unit tests import this file without hatchling
    MetadataHookInterface = object

REPO_URL = "https://github.com/rmagasi/igel-mcp"
RELATIVE_LINK = re.compile(r"\]\((?!https?://|mailto:|#)([^)\s]+)\)")
RELATIVE_SRC = re.compile(r'src="(?!https?://)([^"]+)"')
ALERT = re.compile(r"^> \[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\][ \t]*$", re.MULTILINE)


def pypi_readme(text: str, version: str) -> str:
    """README.md with links that work outside the repository."""

    def absolute(match: re.Match) -> str:
        target = match.group(1)
        last = target.split("#", 1)[0].rstrip("/").rsplit("/", 1)[-1]
        kind = "blob" if "." in last or last in ("LICENSE", "NOTICE") else "tree"
        return f"]({REPO_URL}/{kind}/v{version}/{target})"

    text = RELATIVE_LINK.sub(absolute, text)
    raw = REPO_URL.replace("github.com", "raw.githubusercontent.com")
    text = RELATIVE_SRC.sub(lambda match: f'src="{raw}/v{version}/{match.group(1)}"', text)
    return ALERT.sub(lambda match: f"> **{match.group(1).capitalize()}:**", text)


class PyPIReadme(MetadataHookInterface):
    def update(self, metadata: dict) -> None:
        text = Path(self.root, "README.md").read_text(encoding="utf-8")
        metadata["readme"] = {"content-type": "text/markdown", "text": pypi_readme(text, metadata["version"])}
