"""Import of a client file without the wizard window: igel-mcp client import.

For software deployment and scripts. Runs as the user who will use igel-mcp,
not as SYSTEM: the token goes into that user's secret store and the AI app
entry into that user's profile. Does the same as the wizard's "From an
igel-mcp server" path, with the same code.

The passphrase never comes as an argument (arguments show up in process
lists and deployment logs): it is read from IGEL_MCP_CLIENT_PASSPHRASE, from
stdin, or asked for.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

PASSPHRASE_ENV = "IGEL_MCP_CLIENT_PASSPHRASE"
UMS_PASSWORD_ENV = "IGEL_MCP_CLIENT_UMS_PASSWORD"


class ImportFailed(Exception):
    pass


def choose_apps(wanted: str, apps: list[dict[str, Any]]) -> dict[str, str]:
    """AI apps to register, as {id: config path}. wanted: "found" (every app
    found on this PC), "none", or ids separated by commas."""
    wanted = (wanted or "found").strip().lower()
    if wanted == "none":
        return {}
    known = {a["id"]: a for a in apps}
    if wanted == "found":
        return {a["id"]: a["path"] for a in apps if a["detected"] and a["path"]}
    out: dict[str, str] = {}
    for app_id in (p.strip() for p in wanted.split(",") if p.strip()):
        if app_id not in known:
            raise ImportFailed(f"unknown AI app {app_id!r}, known: {', '.join(known)}, or found, or none")
        if not known[app_id]["path"]:
            raise ImportFailed(f"{known[app_id]['name']} has no config file location on this system")
        out[app_id] = known[app_id]["path"]
    return out


def run(file: str, passphrase: str, *, apps: str = "found", ums_user: str = "", ums_password: str = "",
        test: bool = True, api: Any = None) -> list[str]:
    """Import the client file. Returns what was done, raises ImportFailed."""
    from igel_mcp import wizard_web as ww

    path = Path(file).expanduser()
    if not path.is_file():
        raise ImportFailed(f"client file not found: {path}")
    api = api or ww.Api(open_file=str(path))
    if getattr(api, "_store", None) is None:
        raise ImportFailed("no secret store for this user, the token cannot be stored safely. "
                           "Run the command as the user who will use igel-mcp, not as SYSTEM")
    read = api.remote_import(passphrase)
    if not read["ok"]:
        if read.get("need_passphrase"):
            raise ImportFailed(f"this client file is protected: give its passphrase in {PASSPHRASE_ENV}, "
                               "with --passphrase-stdin, or run the command in a terminal to be asked")
        raise ImportFailed(read["message"])
    state = api.state()
    chosen = choose_apps(apps, state["apps"])
    values = {"IGEL_MCP_CONNECT_URL": read["url"]}
    secrets = {"IGEL_MCP_CONNECT_TOKEN": ""}
    if read["mode"] == "imi":
        if not ums_user or not ums_password:
            raise ImportFailed("this client is permission-bound: give the person's UMS account with "
                               f"--ums-user and its password in {UMS_PASSWORD_ENV}")
        values["IGEL_MCP_CONNECT_UMS_USER"] = ums_user
        secrets["IGEL_MCP_CONNECT_UMS_PASSWORD"] = ums_password
    done: list[str] = []
    if test:
        result = api.remote_test(values, secrets)
        if not result["ok"]:
            raise ImportFailed(f"connection test failed, nothing was changed: {result['message']}. "
                               "Use --no-test to import anyway")
        done.append(result["message"])
    finished = api.finish(values, secrets, state["settings_path"], chosen)
    if not finished["ok"]:
        raise ImportFailed("; ".join(finished["lines"]))
    return done + finished["lines"]


def passphrase_from(env: dict[str, str] | None = None, stdin: Any = None, ask: Any = None) -> str:
    """Environment first, then one line from stdin when given, then a prompt
    without echo when given. Empty when none of them has it."""
    env = os.environ if env is None else env
    if env.get(PASSPHRASE_ENV, "").strip():
        return env[PASSPHRASE_ENV].strip()
    if stdin is not None:
        return stdin.readline().strip()
    if ask is not None:
        return ask("Passphrase of the client file: ").strip()
    return ""
