"""Skills over MCP (SEP-2640, extension io.modelcontextprotocol/skills).

The igel-ums skill ships with the server: every file of the skill directory is
a resource under skill://igel-ums/..., and skills/list and skills/get return
its entry (verbatim frontmatter, SHA-256 digest and size of every file), so a
host that supports the extension loads the skill version that matches the
installed tools. Hosts without support still read the files as plain
resources, and the copy in the repository stays for manual installs.

Read-only like the rest: the files are read from the package, nothing is
generated per request.
"""

from __future__ import annotations

import hashlib
import mimetypes
import re
from importlib import resources
from pathlib import Path
from typing import Any

from mcp.server.extension import Extension, MethodBinding, ResourceBinding
from mcp.server.mcpserver.resources import TextResource
from mcp.shared.exceptions import MCPError
from mcp_types import RequestParams

IDENTIFIER = "io.modelcontextprotocol/skills"
SKILL_NAME = "igel-ums"
INVALID_PARAMS = -32602
MAX_FILES = 512
MAX_BYTES = 16 * 1024 * 1024
_KEY = re.compile(r"^([A-Za-z0-9_-]+):\s*(.*)$")


def skill_dir() -> Path:
    """The skill folder: inside the installed package, or in the repository for
    an editable install."""
    try:
        packaged = Path(str(resources.files("igel_mcp").joinpath("skill_files", SKILL_NAME)))
        if (packaged / "SKILL.md").is_file():
            return packaged
    except (ModuleNotFoundError, NotADirectoryError):
        pass
    repo = Path(__file__).resolve().parents[2] / "skills" / SKILL_NAME
    return repo


def parse_frontmatter(text: str) -> dict[str, str]:
    """The YAML frontmatter of SKILL.md as a dict. Only flat key: value pairs
    with plain or quoted strings, which is what the skill uses. Anything else
    raises, so the advertised frontmatter can never silently differ from the
    file (SEP-2640 requires it verbatim). Windows line endings are accepted, the
    digests cover the raw bytes either way."""
    text = text.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("SKILL.md frontmatter is not closed")
    out: dict[str, str] = {}
    for line in text[4:end].split("\n"):
        if not line.strip():
            continue
        m = _KEY.match(line)
        if not m or line[0].isspace():
            raise ValueError(f"unsupported frontmatter line: {line[:60]!r}")
        key, raw = m.group(1), m.group(2).strip()
        if len(raw) >= 2 and raw[0] == raw[-1] == '"':
            value = raw[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        elif len(raw) >= 2 and raw[0] == raw[-1] == "'":
            value = raw[1:-1].replace("''", "'")
        elif raw and raw[0] in "[{|>&*!":
            raise ValueError(f"unsupported frontmatter value for {key!r}")
        else:
            value = raw
        out[key] = value
    for required in ("name", "description"):
        if not out.get(required):
            raise ValueError(f"SKILL.md frontmatter lacks {required!r}")
    return out


def _mime(path: Path) -> str:
    if path.suffix.lower() == ".md":
        return "text/markdown"
    return mimetypes.guess_type(path.name)[0] or "text/plain"


class SkillsExtension(Extension):
    identifier = IDENTIFIER

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or skill_dir()
        self.files = sorted(p for p in self.root.rglob("*")
                            if p.is_file() and "__pycache__" not in p.parts)
        self.data = {p: p.read_bytes() for p in self.files}
        skill_md = self.root / "SKILL.md"
        if skill_md not in self.data:
            raise ValueError(f"no SKILL.md in {self.root}")
        self.frontmatter = parse_frontmatter(self.data[skill_md].decode("utf-8"))
        if self.frontmatter["name"] != self.root.name:
            raise ValueError("skill name must match its directory name")
        if len(self.files) > MAX_FILES or sum(map(len, self.data.values())) > MAX_BYTES:
            raise ValueError("skill exceeds the SEP-2640 limits (512 files, 16 MiB)")
        self.uri = self.file_uri(skill_md)

    def file_uri(self, path: Path) -> str:
        return f"skill://{self.root.name}/" + path.relative_to(self.root).as_posix()

    def entry(self) -> dict[str, Any]:
        return {
            "uri": self.uri,
            "frontmatter": dict(self.frontmatter),
            "resources": [{"uri": self.file_uri(p),
                           "digest": "sha256:" + hashlib.sha256(self.data[p]).hexdigest(),
                           "size": len(self.data[p])} for p in self.files],
        }

    # -- contributions ----------------------------------------------------

    def resources(self) -> list[ResourceBinding]:
        out = []
        for p in self.files:
            is_main = p.name == "SKILL.md" and p.parent == self.root
            out.append(ResourceBinding(TextResource(
                uri=self.file_uri(p),
                name=self.frontmatter["name"] if is_main else p.relative_to(self.root).as_posix(),
                description=self.frontmatter["description"] if is_main else None,
                mime_type=_mime(p),
                text=self.data[p].decode("utf-8"),
            )))
        return out

    def methods(self) -> list[MethodBinding]:
        ext = self

        class ListParams(RequestParams):
            cursor: str | None = None

        class GetParams(RequestParams):
            uri: str

        async def skills_list(ctx: Any, params: ListParams) -> dict[str, Any]:
            return {"resultType": "complete", "skills": [ext.entry()]}

        async def skills_get(ctx: Any, params: GetParams) -> dict[str, Any]:
            if params.uri != ext.uri:
                raise MCPError(INVALID_PARAMS, f"no skill at {params.uri!r}, this server serves {ext.uri}")
            return {"resultType": "complete", "skill": ext.entry()}

        return [MethodBinding("skills/list", ListParams, skills_list),
                MethodBinding("skills/get", GetParams, skills_get)]
