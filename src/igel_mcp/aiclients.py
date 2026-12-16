"""The AI apps the setup wizard can connect igel-mcp to, and how each one is
told about a local MCP server. Every app gets the same entry, named "igel":
the igel-mcp program with --env-file <settings file>.

  Claude Desktop     claude_desktop_config.json, mcpServers           (JSON)
  ChatGPT            %USERPROFILE%\\.codex\\config.toml, [mcp_servers.igel]
                     shared by the ChatGPT desktop app, Codex CLI and the
                     Codex IDE extension                               (TOML)
  GitHub Copilot     %USERPROFILE%\\.copilot\\mcp-config.json, mcpServers,
                     read by Copilot CLI and VS Code                   (JSON)
  Gemini CLI         %USERPROFILE%\\.gemini\\settings.json, mcpServers   (JSON)

An existing file is backed up and only the igel entry changes. A file that
does not parse is left alone and the error says so.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

SERVER_NAME = "igel"


@dataclass(frozen=True)
class Client:
    id: str
    name: str
    note: str                      # where it works, shown under the name
    paths: Callable[[], list[Path]]
    detect: Callable[[], bool]
    kind: str                      # "json" or "toml"
    entry: Callable[[str, list[str]], dict[str, Any]]


# -- where the config files are -------------------------------------------------

def _home() -> Path:
    return Path(os.environ.get("USERPROFILE") or Path.home())


def _claude_places() -> list[tuple[Path, Path]]:
    """(config file, its folder) for each place Claude Desktop may read, the
    newest first. Windows has three, depending on the app version and how it
    was installed: current MSIX builds read %LOCALAPPDATA%\\Claude-Data\\
    claude_<id>, older MSIX builds the virtualized %LOCALAPPDATA%\\Packages\\
    Claude_<id>\\LocalCache\\Roaming\\Claude, the classic install %APPDATA%\\Claude.
    An entry written only where the app does not read is never loaded (both
    MSIX cases found on a fresh Windows 11 VM, December 2026).

    The virtualized place counts only when Claude Desktop itself made that
    folder. igel-mcp 0.1.0 created it when only the package folder existed.
    Claude Desktop then took the new folder for its data folder and its
    workspace no longer started (found on 2026-12-16, fixed in 0.1.1)."""
    name = "claude_desktop_config.json"
    if sys.platform == "darwin":
        folder = Path.home() / "Library" / "Application Support" / "Claude"
        return [(folder / name, folder)]
    if sys.platform != "win32":
        folder = Path.home() / ".config" / "Claude"
        return [(folder / name, folder)]
    places: list[tuple[Path, Path]] = []
    local = os.environ.get("LOCALAPPDATA")
    appdata = os.environ.get("APPDATA")
    if local:
        places += [(p / name, p) for p in sorted(Path(local, "Claude-Data").glob("[Cc]laude_*")) if p.is_dir()]
        places += [(folder / name, folder)
                   for folder in (p / "LocalCache" / "Roaming" / "Claude"
                                  for p in sorted(Path(local, "Packages").glob("Claude_*")))
                   if folder.is_dir()]
    if appdata:
        folder = Path(appdata) / "Claude"
        places.append((folder / name, folder))
    return places


def claude_config_paths() -> list[Path]:
    """Claude Desktop config files, the one the installed app most likely
    reads first."""
    return [config for config, _ in _claude_places()]


def claude_targets() -> list[Path]:
    """Every Claude Desktop config file whose folder exists. The wizard
    writes the entry into each, so it is loaded whichever one the installed
    version reads. A folder Claude Desktop has not made is never a target."""
    return [config for config, folder in _claude_places() if folder.is_dir()]


def _codex_paths() -> list[Path]:
    base = os.environ.get("CODEX_HOME")
    return [Path(base) / "config.toml" if base else _home() / ".codex" / "config.toml"]


def _copilot_paths() -> list[Path]:
    base = os.environ.get("COPILOT_HOME")
    return [Path(base) / "mcp-config.json" if base else _home() / ".copilot" / "mcp-config.json"]


def _gemini_paths() -> list[Path]:
    return [_home() / ".gemini" / "settings.json"]


def _store_app(prefix: str) -> bool:
    local = os.environ.get("LOCALAPPDATA")
    return bool(local) and any(Path(local, "Packages").glob(prefix + "*"))


def _detect_claude() -> bool:
    appdata = os.environ.get("APPDATA")
    local = os.environ.get("LOCALAPPDATA")
    return (any(p.is_file() for p in claude_config_paths())
            or bool(appdata and Path(appdata, "Claude").is_dir()) or _store_app("Claude_")
            or bool(local and any(Path(local, "Claude-Data").glob("[Cc]laude_*"))))


def _detect_chatgpt() -> bool:
    return _codex_paths()[0].parent.is_dir() or _store_app("OpenAI.ChatGPT") or bool(shutil.which("codex"))


def _detect_copilot() -> bool:
    local = os.environ.get("LOCALAPPDATA", "")
    return (_copilot_paths()[0].parent.is_dir() or bool(shutil.which("code")) or bool(shutil.which("copilot"))
            or bool(local and Path(local, "Programs", "Microsoft VS Code").is_dir()))


def _detect_gemini() -> bool:
    return _gemini_paths()[0].parent.is_dir() or bool(shutil.which("gemini"))


CLIENTS: list[Client] = [
    Client("claude", "Claude Desktop", "Claude Desktop app", claude_config_paths, _detect_claude, "json",
           lambda cmd, args: {"command": cmd, "args": args}),
    Client("chatgpt", "ChatGPT", "ChatGPT desktop app, Codex CLI and the Codex extension", _codex_paths,
           _detect_chatgpt, "toml", lambda cmd, args: {"command": cmd, "args": args}),
    Client("copilot", "GitHub Copilot", "VS Code (agent mode) and Copilot CLI", _copilot_paths, _detect_copilot,
           "json", lambda cmd, args: {"type": "local", "command": cmd, "args": args, "tools": ["*"]}),
    Client("gemini", "Gemini CLI", "Gemini CLI in the terminal, not the Gemini web or phone app", _gemini_paths,
           _detect_gemini, "json", lambda cmd, args: {"command": cmd, "args": args}),
]


def by_id(client_id: str) -> Client:
    for c in CLIENTS:
        if c.id == client_id:
            return c
    raise KeyError(client_id)


# -- writing ----------------------------------------------------------------------

def _backup(path: Path) -> Path | None:
    if not path.is_file():
        return None
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(f"{path.name}.bak-{stamp}")
    shutil.copy2(path, backup)
    return backup


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, "utf-8")
    os.replace(tmp, path)


def merge_json(text: str, entry: dict[str, Any], what: str) -> str:
    data: dict[str, Any] = {}
    if text.strip():
        data = json.loads(text)          # raises on broken JSON, the file stays untouched
        if not isinstance(data, dict):
            raise ValueError(f"{what} is not a JSON object")
    servers = data.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        raise ValueError(f"mcpServers in {what} is not a JSON object")
    servers[SERVER_NAME] = entry
    return json.dumps(data, indent=2) + "\n"


def _toml_loads(text: str) -> dict[str, Any]:
    try:
        import tomllib  # type: ignore[import-not-found]
    except ModuleNotFoundError:   # Python 3.10
        import tomli as tomllib  # type: ignore[import-not-found,no-redef]
    return tomllib.loads(text)


def toml_str(value: str) -> str:
    """A TOML string that keeps Windows backslashes as they are: a literal
    string, or a basic string with escapes when the value holds a quote. A bare
    backslash in a basic string (C:\\Users) stops Codex from starting."""
    if "'" not in value and "\n" not in value:
        return f"'{value}'"
    return json.dumps(value)   # JSON escapes are valid TOML basic-string escapes


_TABLE = re.compile(r"^\s*\[\[?\s*([^\]]+?)\s*\]\]?\s*(#.*)?$")


def merge_toml(text: str, entry: dict[str, Any], what: str) -> str:
    """Replace the [mcp_servers.igel] table (and its sub-tables), keep every
    other line as it was, comments included."""
    if text.strip():
        try:
            _toml_loads(text)
        except Exception as exc:
            raise ValueError(f"{what} is not valid TOML, it was left as it is: {exc}") from exc
    names = {f"mcp_servers.{SERVER_NAME}", f'mcp_servers."{SERVER_NAME}"'}
    out: list[str] = []
    skipping = False
    for line in text.splitlines():
        m = _TABLE.match(line)
        if m:
            name = m.group(1).replace(" ", "")
            skipping = name in names or any(name.startswith(n + ".") for n in names)
        if not skipping:
            out.append(line)
    while out and not out[-1].strip():
        out.pop()
    block = [f"[mcp_servers.{SERVER_NAME}]"]
    for key, value in entry.items():
        if isinstance(value, list):
            block.append(f"{key} = [" + ", ".join(toml_str(str(v)) for v in value) + "]")
        else:
            block.append(f"{key} = {toml_str(str(value))}")
    result = "\n".join(out + ([""] if out else []) + block) + "\n"
    parsed = _toml_loads(result)         # never write a file Codex cannot read
    if parsed.get("mcp_servers", {}).get(SERVER_NAME) != entry:
        raise ValueError(f"the igel entry for {what} did not read back as written")
    return result


def render(client: Client, command: str, settings_path: Path, current: str = "",
           extra: list[str] | None = None) -> str:
    """The file content after adding igel, from the current content. extra:
    arguments after the settings file, ["connect"] for an igel-mcp server."""
    entry = client.entry(command, ["--env-file", str(settings_path), *(extra or [])])
    what = f"the {client.name} config"
    if client.kind == "toml":
        return merge_toml(current, entry, what)
    return merge_json(current, entry, what)


def entry_preview(client: Client, command: str, settings_path: Path, extra: list[str] | None = None) -> str:
    """Only the igel entry, as it will appear in the file."""
    return render(client, command, settings_path, extra=extra).strip()


def check_target(client: Client, config_path: Path) -> None:
    """Refuse a Claude Desktop config file whose folder does not exist. Claude
    Desktop makes its data folder on its first start. A folder made by someone
    else can become its data folder, and then its own files are missing."""
    if client.id == "claude" and not config_path.parent.is_dir():
        raise ValueError(
            f"Claude Desktop has no data folder at {config_path.parent} yet. Start Claude Desktop once, "
            "close it and try again. igel-mcp does not create that folder: Claude Desktop would take it "
            "for its own data folder and its workspace would stop working.")


def register(client: Client, config_path: Path, command: str, settings_path: Path,
             extra: list[str] | None = None) -> Path | None:
    """Add or replace the igel entry, keep everything else. Returns the backup
    of the old file, None if there was none."""
    check_target(client, config_path)
    current = config_path.read_text("utf-8-sig") if config_path.is_file() else ""
    new = render(client, command, settings_path, current, extra)   # raises before anything is touched
    backup = _backup(config_path)
    _write(config_path, new)
    return backup


def _is_ours(entry: Any) -> bool:
    """An igel entry that starts igel-mcp. An entry of that name that starts
    something else is not ours and stays."""
    return isinstance(entry, dict) and "igel-mcp" in str(entry.get("command", "")).lower()


def without_entry(client: Client, text: str) -> str | None:
    """The config text without the igel entry, None when it holds none of
    ours. Everything else stays as it was."""
    if not text.strip():
        return None
    if client.kind == "toml":
        try:
            entry = _toml_loads(text).get("mcp_servers", {}).get(SERVER_NAME)
        except Exception:
            return None                       # not valid TOML: leave it alone
        if not _is_ours(entry):
            return None
        names = {f"mcp_servers.{SERVER_NAME}", f'mcp_servers."{SERVER_NAME}"'}
        out: list[str] = []
        skipping = False
        for line in text.splitlines():
            m = _TABLE.match(line)
            if m:
                name = m.group(1).replace(" ", "")
                skipping = name in names or any(name.startswith(n + ".") for n in names)
            if not skipping:
                out.append(line)
        while out and not out[-1].strip():
            out.pop()
        result = "\n".join(out) + ("\n" if out else "")
        if result.strip():
            _toml_loads(result)               # never write a file Codex cannot read
        return result
    try:
        data = json.loads(text)
    except ValueError:
        return None                           # broken JSON: leave it alone
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    if not isinstance(servers, dict) or not _is_ours(servers.get(SERVER_NAME)):
        return None
    del servers[SERVER_NAME]
    return json.dumps(data, indent=2) + "\n"


def registered() -> list[str]:
    """Names of the AI apps that hold an igel entry of ours."""
    found = []
    for c in CLIENTS:
        for p in c.paths():
            try:
                text = p.read_text("utf-8-sig") if p.is_file() else ""
            except OSError:
                continue
            if without_entry(c, text) is not None:
                found.append(c.name)
                break
    return found


def unregister(client: Client, config_path: Path) -> Path | None:
    """Remove the igel entry from one config file. Returns the backup of the
    file as it was, None when there was nothing to remove."""
    try:
        current = config_path.read_text("utf-8-sig") if config_path.is_file() else ""
    except OSError:
        return None
    new = without_entry(client, current)
    if new is None:
        return None
    backup = _backup(config_path)
    _write(config_path, new)
    return backup


def references(path: Path) -> list[str]:
    """Names of the apps whose config still points at this settings file."""
    found = []
    needles = {str(path), json.dumps(str(path))[1:-1]}
    for c in CLIENTS:
        for p in c.paths():
            try:
                text = p.read_text("utf-8-sig") if p.is_file() else ""
            except OSError:
                continue
            if any(n in text for n in needles):
                found.append(c.name)
                break
    return found
