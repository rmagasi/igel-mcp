"""igel-mcp MCP server: read-only tools for an IGEL UMS.

Two sources: the UMS database (ums_* and db_* tools) and the IGEL Management
Interface IMI v3 (imi_* tools). Only the tools of the configured sources are
offered.
"""

from __future__ import annotations

import argparse
import dataclasses
import functools
import inspect
import json
import os
import threading
from collections import OrderedDict
import sys
import time
from importlib import resources
from pathlib import Path
from typing import Any, Callable, Literal, TypeVar

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from igel_mcp import __version__
from igel_mcp import imi_service as imi
from igel_mcp.config import ConfigError, load_db_config, load_imi_config
from igel_mcp.context import CALL_LOG, CLIENT, CLIENT_MODE, UMS_ACCOUNT, in_server_mode
from igel_mcp.db import Backend, DatabaseError, QueryResult, create_backend
from igel_mcp.guard import QueryRejected, check_select
from igel_mcp.imi import ImiClient, ImiError

SCHEMA_MAP_FILE = "schema-map-ums-12.15.100.md"

INSTRUCTIONS = """\
Read-only access to an IGEL UMS (Universal Management Suite).
Nothing here can change the UMS or a device.

Two sources, each offered only when configured:
- UMS database: ums_* tools answer the common questions with tested queries
  (devices, online state, directories, profiles, effective settings, apps,
  licenses, views, logins). db_* tools for anything else: db_schema_map
  explains the tables, db_find_columns and db_describe_table locate data,
  db_query runs one SELECT.
- IMI (IGEL Management Interface): imi_* tools. The UMS account's permissions
  apply here. imi_device_online is a live check that contacts one device,
  use it when the question is whether a device is reachable right now.
  imi_device_profiles gives the profile order exactly as the UMS computes it.
When both are configured, prefer ums_* for overviews and settings, imi_* for
live state and when the answer must respect UMS permissions.

Notes:
- Times are UTC as stored by the UMS server.
- Secrets (passwords, keys, tokens, encrypted settings) are locked in the
  database and masked in results as ***hidden***. Do not try to work around it.
- Objects in the UMS recycle bin have movedtobin set, filter movedtobin IS NULL.
- Database access is not limited by UMS administrator permissions, results can
  include directories and devices a restricted UMS administrator would not see.
- How to use these tools well (which tool for which question, IGEL concepts,
  troubleshooting playbooks): the skill skill://igel-ums/SKILL.md on this
  server.
- connection_state CONNECTED or DISCONNECTED comes from the UMS without
  contacting the device. state_checked_utc is when the UMS last confirmed
  that state: on every change and about every 5 minutes in between. It is
  not the time the device came online.
"""

# Tool parameters avoid the name "device": MCP bridges may use it for routing
# and drop it (seen with the Claude Desktop remote device bridge).

RO = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True,
                     openWorldHint=False)

def _extensions() -> list[Any]:
    from igel_mcp.skills import SkillsExtension

    try:
        return [SkillsExtension()]
    except (OSError, ValueError) as exc:  # a broken skill must not stop the tools
        print(f"igel-mcp: skill not served: {exc}", file=sys.stderr)
        return []


server = MCPServer(name="igel-mcp", version=__version__, instructions=INSTRUCTIONS,
                   extensions=_extensions())

_backend: Backend | None = None

_imi: ImiClient | None = None

F = TypeVar("F", bound=Callable[..., Any])


_IMI_ACCOUNTS: "OrderedDict[tuple[str, str], ImiClient]" = OrderedDict()
_IMI_ACCOUNTS_LOCK = threading.Lock()
_IMI_ACCOUNTS_MAX = 32


def _imi_for_account(user: str, password: str) -> ImiClient:
    """One IMI session per UMS account a permission-bound client sends, kept in
    a small LRU cache. The key is the account itself: it lives only in this
    process, next to the session that holds the same account anyway."""
    key = (user, password)
    with _IMI_ACCOUNTS_LOCK:
        client = _IMI_ACCOUNTS.get(key)
        if client is not None:
            _IMI_ACCOUNTS.move_to_end(key)
            return client
        try:
            base = load_imi_config(require_account=False)
        except ConfigError as exc:
            raise ToolError(f"configuration error: {exc}") from None
        if base is None:
            raise ToolError("no IMI configured on the server (IGEL_MCP_IMI_URL)")
        client = ImiClient(dataclasses.replace(base, user=user, password=password),
                           account_hint="the UMS account this client sends (IGEL_MCP_CONNECT_UMS_USER "
                                        "and IGEL_MCP_CONNECT_UMS_PASSWORD)")
        _IMI_ACCOUNTS[key] = client
        while len(_IMI_ACCOUNTS) > _IMI_ACCOUNTS_MAX:
            _IMI_ACCOUNTS.popitem(last=False)[1].close()
        return client


def imi_reader() -> imi.Reader:
    global _imi
    account = UMS_ACCOUNT.get()
    if account is not None:
        return imi.Reader(_imi_for_account(*account))
    if in_server_mode() and _mode() == "imi":
        # never the server's own IMI account for a permission-bound client
        raise ToolError("this client is permission-bound and sent no UMS account "
                        "(IGEL_MCP_CONNECT_UMS_USER and IGEL_MCP_CONNECT_UMS_PASSWORD)")
    if _imi is None:
        try:
            cfg = load_imi_config()
        except ConfigError as exc:
            raise ToolError(f"configuration error: {exc}") from None
        if cfg is None:
            raise ToolError("no IMI configured, set IGEL_MCP_IMI_URL, IGEL_MCP_IMI_USER and "
                            "IGEL_MCP_IMI_PASSWORD")
        _imi = ImiClient(cfg)
    return imi.Reader(_imi)


def _imi_cap(max_rows: int | None) -> int:
    limit = _imi.cfg.max_rows if _imi else 200
    return limit if max_rows is None else max(1, min(int(max_rows), limit))


def backend() -> Backend:
    global _backend
    if _backend is None:
        try:
            cfg = load_db_config()
        except ConfigError as exc:
            raise ToolError(f"configuration error: {exc}") from None
        if cfg is None:
            raise ToolError("no UMS database configured: set IGEL_MCP_DB_* for the database and/or "
                            "IGEL_MCP_IMI_* for the IMI (Configuration, https://igel-mcp.com/docs/configuration/)")
        _backend = create_backend(cfg)
    return _backend


def safe(fn: F) -> F:
    """Turn expected errors into clean tool errors without stack traces, and
    log one line per call (client, tool, outcome, duration, no arguments)."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.monotonic()
        outcome = "error"
        try:
            out = fn(*args, **kwargs)
            outcome = "ok"
            return out
        except (DatabaseError, QueryRejected, ImiError) as exc:
            raise ToolError(str(exc)) from None
        except ConfigError as exc:
            raise ToolError(f"configuration error: {exc}") from None
        finally:
            CALL_LOG.info("call client=%s tool=%s %s %.2fs", CLIENT.get(), fn.__name__, outcome,
                          time.monotonic() - start)

    return wrapper  # type: ignore[return-value]


def _server_cap() -> int:
    try:
        return max(1, min(int(os.environ.get("IGEL_MCP_MAX_ROWS", "200")), 5000))
    except ValueError:
        return 200


def _cap_note(out: dict[str, Any], requested: Any) -> None:
    """Explain a cut-off list: how many rows, the server cap, what to do instead."""
    cap = _server_cap()
    shown = out.get("row_count", len(out.get("rows", []) or []))
    if isinstance(requested, int) and 0 < requested < cap:
        hint = f"raise max_rows (up to {cap}) or narrow with a filter"
    else:
        hint = ("narrow with a filter, use an overview tool (ums_os_versions, ums_app_overview, "
                "ums_license_overview, ums_directory_tree), or count with db_query (SELECT count(*) ...)")
    notes = [n for n in out.get("notes", []) if not str(n).startswith("Only the first")]
    notes.append(f"Only the first {shown} rows are shown, more exist. One call returns at most {cap} "
                 f"rows (IGEL_MCP_MAX_ROWS on the server): {hint}.")
    out["notes"] = notes


def _mode() -> str:
    """full or imi: the server-mode client's mode, else IGEL_MCP_MODE."""
    mode = CLIENT_MODE.get()
    if in_server_mode():
        # Fail closed: in server mode the mode comes from the client token only.
        # Without it the call cannot be tied to a client, so it is refused
        # instead of running as a full client.
        if mode not in ("full", "imi"):
            CALL_LOG.error("refused a call without a client mode (client %s)", CLIENT.get())
            raise ToolError("this call could not be tied to a client token, it was refused. "
                            "Reconnect the client, and report it if it happens again.")
        return mode
    return mode or (os.environ.get("IGEL_MCP_MODE", "full").strip().lower() or "full")


def _is_db_tool(name: str) -> bool:
    return name.startswith(("ums_", "db_"))


#: schema version per backend with the time it was read. A UMS update changes
#: it while a server keeps running, so it is read again after an hour.
_SCHEMA_SEEN: dict[int, tuple[float, str | None]] = {}
_SCHEMA_TTL = 3600.0


def _schema_version(b: Backend) -> str | None:
    now = time.monotonic()
    seen = _SCHEMA_SEEN.get(id(b))
    if seen and now - seen[0] < _SCHEMA_TTL:
        return seen[1]
    version: str | None
    try:
        rec = b.known("ums_summary").as_records()[0]
        version = str(rec["schema_version"]) if rec.get("schema_version") else None
    except (DatabaseError, KeyError, IndexError):
        version = None
    _SCHEMA_SEEN[id(b)] = (now, version)
    return version


def _schema_note() -> str | None:
    """The warning for an untested UMS schema version. Raises in strict mode.
    None when the version is a tested one, the check is off, or no database
    answers (the tool itself then reports that)."""
    from igel_mcp import schemacheck

    how = schemacheck.mode()
    if how == "off":
        return None
    try:
        b = backend()
    except ToolError:
        return None
    version = _schema_version(b)
    if schemacheck.is_tested(version):
        return None
    if how == "strict":
        raise ToolError(schemacheck.refusal(version, __version__))
    return schemacheck.warning(version, __version__)


def tool(fn: F) -> F:
    """Register a tool for MCP clients. The answer goes out once, as compact JSON
    text (no structured copy, no indentation): the same data in about a third of
    the size. The module-level function keeps returning dicts for tests and code."""

    @functools.wraps(fn)
    def mcp_wrapper(*args: Any, **kwargs: Any) -> str:
        mode = _mode()   # every tool: refuses a server-mode call without a client mode
        if _is_db_tool(fn.__name__) and mode == "imi":
            raise ToolError("database tools are not available to a permission-bound client: use the "
                            "imi_* tools, they show what the UMS account may see")
        note = _schema_note() if _is_db_tool(fn.__name__) else None
        out = fn(*args, **kwargs)
        if isinstance(out, str):
            return out
        if isinstance(out, dict) and out.get("truncated"):
            _cap_note(out, kwargs.get("max_rows"))
        if note and isinstance(out, dict):
            out["notes"] = [*out.get("notes", []), note]
        return json.dumps(out, ensure_ascii=False, separators=(",", ":"), default=str)

    # evaluated types: the module uses postponed annotations, the SDK builds its
    # argument model from this signature
    mcp_wrapper.__signature__ = inspect.signature(fn, eval_str=True).replace(  # type: ignore[attr-defined]
        return_annotation=str)
    server.tool(annotations=RO, structured_output=False)(mcp_wrapper)
    return fn


def result(res: QueryResult, **extra: Any) -> dict[str, Any]:
    out: dict[str, Any] = dict(extra)
    out.update(res.summary())
    out["rows"] = res.as_records()
    return out


def _like(pattern: str | None) -> str | None:
    if pattern is None or not pattern.strip():
        return None
    p = pattern.strip().replace("*", "%")
    return p if "%" in p or "_" in p else f"%{p}%"


def _resolve_device(b: Backend, identifier: str) -> int | dict[str, Any]:
    """tcid for a name, unit ID, MAC, tcid or IP, or a dict listing the matches."""
    found = b.known("find_device", {"key": identifier.strip()}, max_rows=20)
    ids = [row[0] for row in found.rows]
    if not ids:
        raise ToolError(f"no device matches {identifier!r}")
    if len(ids) > 1:
        devices = [b.known("device_core", {"tcid": i}).as_records()[0] for i in ids]
        return {"ambiguous": True, "matches": [
            {k: d[k] for k in ("tcid", "name", "unit_id", "last_ip")} for d in devices]}
    return ids[0]


# -- UMS overview -------------------------------------------------------------

@tool
@safe
def ums_summary() -> dict[str, Any]:
    """UMS schema version, servers and counts of devices, online devices,
    directories, profiles, views and admin accounts."""
    return result(backend().known("ums_summary"))


@tool
@safe
def ums_list_devices(
    name: str | None = None,
    connection_state: Literal["CONNECTED", "DISCONNECTED"] | None = None,
    os_version: str | None = None,
    max_rows: int = 200,
) -> dict[str, Any]:
    """List devices from the UMS database: name, IP, IGEL OS version, device type,
    online state as the UMS last recorded it, and directory. Filters: name
    (substring, * as wildcard), connection_state (CONNECTED or DISCONNECTED),
    os_version (exact, like 12.10.1+2). Returns up to max_rows (default 200).
    The database is not limited by UMS administrator permissions. Use
    imi_list_devices when the list must respect what the UMS account may see,
    and imi_device_online to check live whether one device is reachable."""
    res = backend().known(
        "list_devices",
        {"name": _like(name), "state": connection_state, "os_version": os_version},
        max_rows=max_rows,
    )
    return result(res)


@tool
@safe
def ums_get_device(identifier: str) -> dict[str, Any]:
    """Everything the UMS database holds about one device: identity, hardware,
    online state, directory path, effective profiles, apps, licenses, network
    adapters, custom attributes and the settings changed on the device itself.
    identifier is the device name, unit ID or MAC, internal tcid or last known
    IP. Start here for questions about one device. For the profile order exactly
    as the UMS computes it use imi_device_profiles, for a live reachability
    check imi_device_online."""
    b = backend()
    tcid = _resolve_device(b, identifier)
    if isinstance(tcid, dict):
        return tcid
    p = {"tcid": tcid}
    core = b.known("device_core", p).as_records()[0]
    core["directory_path"] = b.known("device_directory_path", p).as_records()[0]["directory_path"]
    settings = b.known("device_settings", p)
    return {
        "device": core,
        "profiles": b.known("device_profiles", p).as_records(),
        "apps": b.known("device_apps", p).as_records(),
        "licenses": b.known("device_licenses", p).as_records(),
        "network_adapters": b.known("device_network_adapters", p).as_records(),
        "custom_attributes": b.known("device_attributes", p).as_records(),
        "device_settings": settings.as_records(),
        "masked_values": settings.masked,
    }


@tool
@safe
def ums_effective_settings(identifier: str, setting_filter: str | None = None) -> dict[str, Any]:
    """Which setting values actually apply on one device, and where each comes
    from. Resolves the UMS profile priority rules: a profile beats a setting
    made on the device, the closer profile beats the one further away (direct
    assignment, then the device's directory, then each directory above), the
    newer profile wins on an equal footing, priority profiles beat all standard
    profiles in reverse order. Lists overridden values too. Free instances
    (sessions, Wi-Fi networks) are listed separately, they add up instead of
    overriding. Covers settings set by a profile or on the device, everything
    else stays at the app default. setting_filter is a substring of the setting
    name, for example vncserver or keyboard. identifier is the device name,
    unit ID or MAC, tcid or IP."""
    from igel_mcp.effective import Assignment, collect_instances, effective_settings

    b = backend()
    tcid = _resolve_device(b, identifier)
    if isinstance(tcid, dict):
        return tcid
    p = {"tcid": tcid}
    assignments = [
        Assignment(r["profileid"], r["name"], bool(r["is_master_profile"]), r["distance"], r["via"])
        for r in b.known("effective_assignments", p, max_rows=b.CATALOG_ROWS).as_records()
    ]
    ids = sorted({a.profileid for a in assignments})
    prof = b.known("effective_profile_settings", {"ids": ids}, max_rows=b.CATALOG_ROWS).as_records() if ids else []
    dev = b.known("device_settings", p, max_rows=b.CATALOG_ROWS).as_records()
    flt = (setting_filter or "").strip().lower()
    if flt:
        prof = [r for r in prof if flt in r["classname"].lower()]
        dev = [r for r in dev if flt in r["classname"].lower()]
    classes = sorted({r["classname"] for r in prof} | {r["classname"] for r in dev})
    defaults: dict[tuple[str, int], Any] = {}
    if classes:
        for r in b.known("effective_defaults", {"tcid": tcid, "classes": classes},
                         max_rows=b.CATALOG_ROWS).as_records():
            defaults.setdefault((r["classname"], r["instancenr"]), r["defaultvalue"])
    ordered, settings = effective_settings(assignments, prof, dev, defaults)
    pinst = b.known("effective_profile_instances", {"ids": ids}, max_rows=b.CATALOG_ROWS).as_records() if ids else []
    dinst = b.known("effective_device_instances", p, max_rows=b.CATALOG_ROWS).as_records()
    if flt:
        pinst = [r for r in pinst if flt in r["classname"].lower()]
        dinst = [r for r in dinst if flt in r["classname"].lower()]
    core = b.known("device_core", p).as_records()[0]
    out: dict[str, Any] = {
        "device": core["name"],
        "profiles_by_priority": [
            {"profile": a.name, "via": a.via,
             **({"priority_profile": True} if a.priority_profile else {})} for a in ordered],
        "settings": [r.as_dict() for r in settings],
        "free_instances": collect_instances(ordered, pinst, dinst),
        "notes": [
            "Values are stored with angle brackets, <de> means de.",
            "Not covered: Shared Workplace user profiles, firmware customizations, "
            "Universal Firmware Updates. Variable substitution is flagged, not resolved.",
        ],
    }
    extra = b.known("effective_device_profile_instance_values", p, max_rows=b.CATALOG_ROWS)
    if extra.rows:
        out["device_values_for_profile_instances"] = extra.as_records()
    _with_locations(b, out["settings"])
    return out


#: setting classes and page paths per app version, the page description of a
#: version never changes
_PAGE_CLASSES: dict[tuple[str, Any], frozenset[str]] = {}
_PAGE_LOCATIONS: dict[tuple[str, Any], dict[str, str]] = {}


def _read_pages(b: Backend) -> tuple[str, list[Any]] | None:
    """Read the configuration pages of every app version that is installed on a
    device into the caches. None when they cannot be read on this database."""
    from igel_mcp.fleet_settings import as_text, classes_on_pages
    from igel_mcp.setting_pages import locations

    cfg = getattr(b, "cfg", None)
    where = f"{getattr(cfg, 'host', '')}/{getattr(cfg, 'name', '')}" if cfg is not None else str(id(b))
    try:
        ids = [r["app_version_id"] for r in
               b.known("fleet_page_versions", max_rows=b.CATALOG_ROWS).as_records()]
        missing = [i for i in ids if (where, i) not in _PAGE_CLASSES]
        for i in range(0, len(missing), 5):   # a page description is up to 600 KB
            for r in b.known_raw("fleet_pages", {"ids": missing[i:i + 5]}):
                text = as_text(r["pagedesc"])
                key = (where, r["app_version_id"])
                _PAGE_CLASSES[key] = classes_on_pages(text)
                _PAGE_LOCATIONS[key] = locations(text, as_text(r.get("translations")))
    except Exception:   # an unreadable page must not break a tool
        return None
    return where, ids


def _setting_classes_on_pages(b: Backend) -> set[str] | None:
    """Every setting class named on a configuration page of an app version that
    is installed on a device. None when the pages cannot be read on this
    database, the report then falls back to its short built-in list."""
    read = _read_pages(b)
    if read is None:
        return None
    where, ids = read
    found: set[str] = set()
    for i in ids:
        found |= _PAGE_CLASSES.get((where, i), frozenset())
    return found or None


def _setting_locations(b: Backend) -> dict[str, str]:
    """Where each setting sits in the Setup ("User Interface > Input > Keyboard"),
    for the installed app versions. Empty when the pages cannot be read."""
    read = _read_pages(b)
    if read is None:
        return {}
    where, ids = read
    found: dict[str, str] = {}
    for i in ids:
        for cls, path in _PAGE_LOCATIONS.get((where, i), {}).items():
            found.setdefault(cls, path)
    return found


def _with_locations(b: Backend, rows: list[dict[str, Any]], key: str = "setting") -> None:
    """Add the Setup page path to rows that name a setting, in place."""
    if not rows:
        return
    where = _setting_locations(b)
    for row in rows:
        path = where.get(str(row.get(key) or ""))
        if path:
            row["location"] = path


@tool
@safe
def ums_device_settings_report(setting_filter: str | None = None, directory: str | None = None,
                               include_all: bool = False,
                               max_devices: int = 50) -> dict[str, Any]:
    """Which devices carry settings made directly on the device instead of in a
    profile, for the whole fleet. First a summary per setting: on how many
    devices, how often active and how often overridden by a profile, the most
    common values. Then the devices with each setting marked active or
    overridden and the profile that wins. Use it for questions like "where is
    configuration set on devices themselves", "which devices drift from the
    profiles", "is anything left on devices that a profile should own".
    setting_filter is a substring of the setting name, directory a path from
    ums_directory_tree (with everything below it). The device list holds only
    settings a person can make on a configuration page. Settings that are
    device-specific by nature (host name, IP address) or written by the system
    carry a kind, are counted in the summary and left out of the device list
    unless include_all is set. For one device in full detail use
    ums_effective_settings."""
    from igel_mcp.fleet_settings import ReportError, build_report, classify

    b = backend()

    def rows(name: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        return b.known(name, params, max_rows=b.CATALOG_ROWS).as_records()

    found = b.known("fleet_device_settings", max_rows=b.CATALOG_ROWS)
    dev = found.as_records()
    flt = (setting_filter or "").strip().lower()
    classes = sorted({r["classname"] for r in dev if not flt or flt in r["classname"].lower()})
    prof: list[dict[str, Any]] = []
    for i in range(0, len(classes), 500):   # stay far below the parameter limit of SQL Server
        prof.extend(rows("fleet_profile_settings", {"classes": classes[i:i + 500]}))
    machine = {r["classname"] for r in rows("fleet_machine_specific")}
    on_pages = _setting_classes_on_pages(b)
    kinds = classify({r["classname"] for r in dev}, machine, on_pages)
    try:
        out = build_report(
            dev, rows("fleet_device_dirs"), rows("fleet_direct_profiles"), rows("fleet_dirs"),
            rows("fleet_dir_profiles"), prof, rows("fleet_device_instances"),
            devices_total=rows("fleet_device_count")[0]["n"],
            setting_filter=setting_filter, directory=directory,
            include_all=include_all, max_devices=max_devices,
            kinds=kinds, pages_read=on_pages is not None)
    except ReportError as exc:
        raise ToolError(str(exc)) from None
    if found.truncated:
        out["notes"].append(f"The fleet holds more than {b.CATALOG_ROWS} device settings, the report "
                            "covers the first ones only. Narrow it with db_query.")
    _with_locations(b, out["settings"])
    return out


@tool
@safe
def ums_directory_tree(max_rows: int | None = None) -> dict[str, Any]:
    """All device directories from the UMS database as full paths (for example
    Lab/Office), each with the number of devices directly in it
    (devices_direct), including all directories below (devices_total), and the
    profiles assigned to it. Use it to find the path or id that
    ums_devices_in_directory expects. Not limited by UMS administrator
    permissions, use imi_directory_tree when the tree must show only what the
    UMS account may see."""
    b = backend()
    recs = b.known("directory_tree", max_rows=b.CATALOG_ROWS).as_records()
    totals = {r["path"]: int(r["devices_direct"] or 0) for r in recs}
    for r in recs:   # add each directory's own devices to every directory above it
        parts = r["path"].split("/")
        for i in range(1, len(parts)):
            parent = "/".join(parts[:i])
            if parent in totals:
                totals[parent] += int(r["devices_direct"] or 0)
    cap = b.cap(max_rows)
    rows = [{**r, "devices_total": totals[r["path"]]} for r in recs]
    return {"row_count": min(len(rows), cap), "truncated": len(rows) > cap, "rows": rows[:cap]}


@tool
@safe
def ums_devices_in_directory(directory: str, include_subdirectories: bool = True,
                             max_rows: int = 200) -> dict[str, Any]:
    """Devices in one device directory, from the UMS database. directory is the
    path as shown by ums_directory_tree (for example Lab/Office), the directory
    id, or a directory name when it is unique. Includes all directories below by
    default, set include_subdirectories to false for the directory alone.
    Returns up to max_rows (default 200). A name that matches several
    directories gives an error that lists them. Use imi_devices_in_directory
    when the result must respect UMS permissions."""
    b = backend()
    tree = b.known("directory_tree", max_rows=b.CATALOG_ROWS).as_records()
    key = directory.strip().strip("/")
    match = [d for d in tree if str(d["dirid"]) == key or d["path"].lower() == key.lower()]
    if not match:   # a directory name alone, when it is unique
        match = [d for d in tree if d["path"].rsplit("/", 1)[-1].lower() == key.lower()]
    if not match:
        raise ToolError(f"no device directory {directory!r}, see ums_directory_tree")
    if len(match) > 1:
        paths = sorted(d["path"] for d in match)
        more = f" and {len(paths) - 10} more" if len(paths) > 10 else ""
        raise ToolError(f"{directory!r} matches {len(paths)} directories: {', '.join(paths[:10])}{more}. "
                        "Use the full path or the dirid")
    dirid = match[0]["dirid"]
    res = b.known("devices_in_directory", {"dirid": dirid, "recursive": include_subdirectories},
                  max_rows=max_rows)
    return result(res, directory=match[0]["path"])


# -- Profiles, views ----------------------------------------------------------

@tool
@safe
def ums_list_profiles() -> dict[str, Any]:
    """All profiles from the UMS database, each with the app it is based on and
    where it is assigned. Takes no arguments. Use it for an overview or to find
    a profile's exact name. Follow up with ums_profile_settings for what one
    profile sets, or ums_profile_usage for how many devices each profile
    reaches. imi_list_profiles is the same list through the IMI, within the UMS
    account's permissions."""
    return result(backend().known("list_profiles", max_rows=5000))


@tool
@safe
def ums_profile_settings(profile: str) -> dict[str, Any]:
    """Settings stored in one profile, including instances such as sessions or
    Wi-Fi networks. Secret values are masked. profile is the name or id."""
    b = backend()
    profiles = b.known("list_profiles", max_rows=b.CATALOG_ROWS).as_records()
    key = profile.strip()
    match = [p for p in profiles if str(p["profileid"]) == key or p["name"].lower() == key.lower()]
    if not match:
        raise ToolError(f"no profile {profile!r}, see ums_list_profiles")
    res = b.known("profile_settings", {"profileid": match[0]["profileid"]}, max_rows=2000)
    out = result(res, profile=match[0]["name"])
    _with_locations(b, out["rows"], key="classname")
    return out


def _profile(b: Backend, profile: str) -> dict[str, Any]:
    profiles = b.known("list_profiles", max_rows=b.CATALOG_ROWS).as_records()
    key = profile.strip()
    match = [p for p in profiles if str(p["profileid"]) == key or p["name"].lower() == key.lower()]
    if not match:
        raise ToolError(f"no profile {profile!r}, see ums_list_profiles")
    if len(match) > 1:
        raise ToolError(f"{len(match)} profiles are named {profile!r}, use the profile id: "
                        + ", ".join(str(p["profileid"]) for p in match))
    return match[0]


@tool
@safe
def ums_find_setting(setting: str, value: str | None = None, max_devices: int = 20) -> dict[str, Any]:
    """Where is a setting set, in the whole UMS: every profile that sets it, with
    the value, and every device that carries it itself. Use it for "which
    profile sets the wallpaper", "where is the time zone configured", "who
    sets keyboard layout to de_CH". setting is a part of the setting name, for
    example keyboard.layout, timezone or wallpaper. value narrows to settings
    whose value contains it. Each setting comes with its place in the Setup
    (location) when the UMS knows it. For what applies on one device and why,
    use ums_effective_settings."""
    b = backend()
    part = setting.strip().strip("%*")
    if len(part) < 3:
        raise ToolError("setting: give at least 3 characters of the setting name, for example keyboard")
    pat = {"pat": "%" + part.replace("*", "%") + "%"}
    want = (value or "").strip().lower()

    def keep(row: dict[str, Any]) -> bool:
        return not want or want in str(row.get("pvalue") or "").lower()

    found: dict[str, dict[str, Any]] = {}

    def entry(cls: str) -> dict[str, Any]:
        return found.setdefault(cls, {"setting": cls, "profiles": [], "_values": {}, "_devices": []})

    for name in ("find_profile_settings", "find_profile_instance_settings"):
        for r in b.known(name, pat, max_rows=b.CATALOG_ROWS).as_records():
            if keep(r):
                item: dict[str, Any] = {"profile": r["profile_name"], "value": r["pvalue"]}
                if r["instancenr"] not in (-1, None):
                    item["instance"] = r["instancenr"]
                entry(r["classname"])["profiles"].append(item)
    for name in ("find_device_settings", "find_device_instance_settings"):
        for r in b.known(name, pat, max_rows=b.CATALOG_ROWS).as_records():
            if keep(r):
                e = entry(r["classname"])
                e["_values"][r["pvalue"]] = e["_values"].get(r["pvalue"], 0) + 1
                if r["device_name"] not in e["_devices"]:
                    e["_devices"].append(r["device_name"])

    cap = max(1, int(max_devices))
    rows = []
    for cls in sorted(found):
        e = found[cls]
        row: dict[str, Any] = {"setting": cls, "profiles": e["profiles"]}
        if e["_devices"]:
            row["on_devices"] = {
                "count": len(e["_devices"]),
                "values": [{"value": v, "count": n}
                           for v, n in sorted(e["_values"].items(), key=lambda kv: -kv[1])[:5]],
                "devices": e["_devices"][:cap],
            }
        rows.append(row)
    limit = 40
    out: dict[str, Any] = {"searched_for": part, "settings_found": len(rows), "settings": rows[:limit]}
    if value:
        out["value_contains"] = value
    notes = ["A profile value wins over a value set on the device itself. ums_effective_settings "
             "shows which value applies on one device.",
             "Values are stored with angle brackets, <de> means de."]
    if len(rows) > limit:
        notes.append(f"Only the first {limit} of {len(rows)} matching settings are shown, give a "
                     "longer part of the name.")
    if not rows:
        notes.append("Nothing sets a setting with that name. A setting that is nowhere set runs "
                     "with its default. Try a shorter or different part of the name.")
    out["notes"] = notes
    _with_locations(b, out["settings"])
    return out


@tool
@safe
def ums_compare_profiles(profile_a: str, profile_b: str) -> dict[str, Any]:
    """What differs between two profiles: settings only one of them sets, and
    settings both set with different values. Sessions and other list entries
    are compared by how many each profile holds per kind. profile_a and
    profile_b are profile names or ids."""
    b = backend()
    pa, pb = _profile(b, profile_a), _profile(b, profile_b)
    ids = [pa["profileid"], pb["profileid"]]
    if ids[0] == ids[1]:
        raise ToolError("that is the same profile twice")
    rows = b.known("effective_profile_settings", {"ids": ids}, max_rows=b.CATALOG_ROWS).as_records()
    side: dict[Any, dict[tuple[str, Any], Any]] = {ids[0]: {}, ids[1]: {}}
    for r in rows:
        side[r["profileid"]][(r["classname"], r["instancenr"])] = r["pvalue"]
    a, bb = side[ids[0]], side[ids[1]]

    def item(key: tuple[str, Any], **extra: Any) -> dict[str, Any]:
        out: dict[str, Any] = {"setting": key[0]}
        if key[1] not in (-1, None):
            out["instance"] = key[1]
        out.update(extra)
        return out

    different = [item(k, a=a[k], b=bb[k]) for k in sorted(set(a) & set(bb)) if a[k] != bb[k]]
    only_a = [item(k, value=a[k]) for k in sorted(set(a) - set(bb))]
    only_b = [item(k, value=bb[k]) for k in sorted(set(bb) - set(a))]
    inst = b.known("effective_profile_instances", {"ids": ids}, max_rows=b.CATALOG_ROWS).as_records()
    kinds: dict[str, dict[Any, set[Any]]] = {}
    for r in inst:
        kinds.setdefault(r["instance_class"], {ids[0]: set(), ids[1]: set()})[r["profileid"]].add(r["instanceid"])
    entries = [{"kind": k, "a": len(v[ids[0]]), "b": len(v[ids[1]])} for k, v in sorted(kinds.items())]
    out = {
        "a": pa["name"], "b": pb["name"],
        "same_settings": len([k for k in set(a) & set(bb) if a[k] == bb[k]]),
        "different_values": different, "only_in_a": only_a, "only_in_b": only_b,
        "list_entries": entries,
        "notes": ["list_entries counts sessions, Wi-Fi networks and similar entries per kind, "
                  "ums_profile_settings shows their content.",
                  "Values are stored with angle brackets, <de> means de."],
    }
    for part in ("different_values", "only_in_a", "only_in_b"):
        _with_locations(b, out[part])
    return out


@tool
@safe
def ums_compare_devices(device_a: str, device_b: str, setting_filter: str | None = None) -> dict[str, Any]:
    """Why do two devices behave differently: the settings whose effective value
    or source differs between them, and the profiles only one of them gets.
    Only settings that a profile or the device itself sets are compared,
    everything else runs with the app default on both. device_a and device_b
    are device names, unit IDs, MACs, tcids or IPs, setting_filter a part of
    the setting name."""
    ea = ums_effective_settings(device_a, setting_filter)
    eb = ums_effective_settings(device_b, setting_filter)
    for found in (ea, eb):
        if found.get("ambiguous"):
            return found
    if ea["device"] == eb["device"]:
        raise ToolError("that is the same device twice")

    def keyed(e: dict[str, Any]) -> dict[tuple[str, Any], dict[str, Any]]:
        return {(s["setting"], s.get("instance")): s for s in e["settings"]}

    a, bb = keyed(ea), keyed(eb)

    def brief(s: dict[str, Any]) -> dict[str, Any]:
        return {"value": s["value"], "source": s["source"]}

    def item(key: tuple[str, Any], **extra: Any) -> dict[str, Any]:
        out: dict[str, Any] = {"setting": key[0]}
        if key[1] is not None:
            out["instance"] = key[1]
        out.update(extra)
        return out

    different = [item(k, a=brief(a[k]), b=brief(bb[k])) for k in sorted(set(a) & set(bb), key=str)
                 if a[k]["value"] != bb[k]["value"]]
    same_value_other_source = [item(k, value=a[k]["value"], a_source=a[k]["source"], b_source=bb[k]["source"])
                               for k in sorted(set(a) & set(bb), key=str)
                               if a[k]["value"] == bb[k]["value"] and a[k]["source"] != bb[k]["source"]]
    only_a = [item(k, **brief(a[k]), b_default=a[k].get("default")) for k in sorted(set(a) - set(bb), key=str)]
    only_b = [item(k, **brief(bb[k]), a_default=bb[k].get("default")) for k in sorted(set(bb) - set(a), key=str)]
    names_a = [p["profile"] for p in ea["profiles_by_priority"]]
    names_b = [p["profile"] for p in eb["profiles_by_priority"]]
    out = {
        "a": ea["device"], "b": eb["device"],
        "profiles_only_a": [p for p in names_a if p not in names_b],
        "profiles_only_b": [p for p in names_b if p not in names_a],
        "different_values": different,
        "set_only_on_a": only_a, "set_only_on_b": only_b,
        "same_value_from_another_source": same_value_other_source,
        "same": len([k for k in set(a) & set(bb) if a[k]["value"] == bb[k]["value"]
                     and a[k]["source"] == bb[k]["source"]]),
        "notes": ["set_only_on_a: a profile or the device sets it on a, b runs with the app default "
                  "(b_default when the UMS knows it), and the other way round.",
                  "Sessions and other list entries are not compared here, ums_effective_settings "
                  "lists them per device as free_instances."],
    }
    b = backend()
    for part in ("different_values", "set_only_on_a", "set_only_on_b", "same_value_from_another_source"):
        _with_locations(b, out[part])
    return out


@tool
@safe
def ums_hygiene_report(max_items: int = 50) -> dict[str, Any]:
    """What is left lying around in the UMS: profiles assigned nowhere, profiles
    without settings, device directories without devices, devices no profile
    reaches, devices outside any directory, and app installations in an error
    state. A starting point for a clean-up or a health check. Each list shows
    a count and the first max_items entries."""
    from igel_mcp import hygiene
    from igel_mcp.fleet_settings import directory_paths

    b = backend()

    def rows(name: str) -> list[dict[str, Any]]:
        return b.known(name, max_rows=b.CATALOG_ROWS).as_records()

    dirs = rows("fleet_dirs")
    return hygiene.build(
        rows("fleet_profiles"), rows("fleet_devices"), dirs, rows("fleet_device_dirs"),
        rows("fleet_direct_profiles"), rows("fleet_dir_profiles"),
        rows("fleet_profile_setting_counts"), rows("fleet_profile_instance_counts"),
        rows("fleet_app_errors"), paths=directory_paths(dirs), max_items=max_items)


@tool
@safe
def ums_profile_usage(max_items: int = 10) -> dict[str, Any]:
    """How far each profile reaches: the number of devices it is assigned to
    directly, the number it reaches through directories, and the directories
    it is assigned to. Sorted by devices reached. Use it for "which profiles
    matter most", "what would a change to this profile touch", "which
    profiles reach nothing"."""
    from igel_mcp import fleet_overview
    from igel_mcp.fleet_settings import directory_paths

    b = backend()

    def rows(name: str) -> list[dict[str, Any]]:
        return b.known(name, max_rows=b.CATALOG_ROWS).as_records()

    dirs = rows("fleet_dirs")
    return fleet_overview.profile_usage(
        rows("fleet_profiles"), rows("fleet_devices"), dirs, rows("fleet_device_dirs"),
        rows("fleet_direct_profiles"), rows("fleet_dir_profiles"),
        paths=directory_paths(dirs), max_items=max_items)


@tool
@safe
def ums_version_spread(max_devices: int = 20) -> dict[str, Any]:
    """Which versions run in the fleet: IGEL OS versions and, per app, its
    versions with device counts, the most common version and the devices on
    another one. Apps with several versions come first. Use it for "is the
    fleet on one version", "which devices are behind", "who still runs the old
    Citrix app". For install states and errors use ums_app_overview."""
    from igel_mcp import fleet_overview

    b = backend()
    return fleet_overview.version_spread(
        b.known("fleet_device_os", max_rows=b.CATALOG_ROWS).as_records(),
        b.known("fleet_device_apps", max_rows=b.CATALOG_ROWS).as_records(),
        max_devices=max_devices)


@tool
@safe
def ums_list_views() -> dict[str, Any]:
    """The saved views of the UMS (device filters), each with its filter
    expression. Takes no arguments. Use it to see which views exist and what
    they select. It returns the definitions, not the devices that match."""
    return result(backend().known("list_views", max_rows=5000))


# -- Fleet overviews ----------------------------------------------------------

@tool
@safe
def ums_os_versions() -> dict[str, Any]:
    """IGEL OS versions in use, from the UMS database, each with the number of
    devices and how many of them are online. Takes no arguments. Use it for
    "which OS versions do we run". For app versions and the devices that are
    behind use ums_version_spread. imi_list_firmwares is the IMI counterpart,
    within the UMS account's permissions."""
    return result(backend().known("os_versions", max_rows=5000))


@tool
@safe
def ums_app_overview() -> dict[str, Any]:
    """Installed app versions across all devices with install state and error flag."""
    return result(backend().known("app_overview", max_rows=5000))


@tool
@safe
def ums_license_overview(expiring_within_days: int | None = None) -> dict[str, Any]:
    """Device license state per service set. With expiring_within_days, lists
    the devices whose licenses expire within that many days instead."""
    b = backend()
    if expiring_within_days is not None:
        days = max(0, min(int(expiring_within_days), 3650))
        return result(b.known("licenses_expiring", {"days": days}, max_rows=5000),
                      expiring_within_days=days)
    return result(b.known("license_overview", max_rows=5000))


@tool
@safe
def ums_login_history(device_name: str | None = None, user: str | None = None,
                      days: int = 30, max_rows: int = 200) -> dict[str, Any]:
    """User logins on devices as reported to the UMS, newest first. Filters:
    device_name, user name (substring, * as wildcard), last N days. Empty when
    the devices use no login method that reports to the UMS."""
    days = max(1, min(int(days), 3650))
    res = backend().known("login_history",
                          {"device": device_name, "user": _like(user), "days": days},
                          max_rows=max_rows)
    return result(res, days=days)


# -- Explorer -----------------------------------------------------------------

@tool
@safe
def db_list_tables(name_filter: str | None = None) -> dict[str, Any]:
    """Tables of the UMS schema with approximate row counts and whether columns
    are locked for secrets. name_filter is a substring."""
    from igel_mcp import allowlist

    res = backend().list_tables()
    idx = res.columns.index("table_name")
    unknown = sorted(str(r[idx]) for r in res.rows if not allowlist.is_known_table(str(r[idx])))
    if name_filter:
        f = name_filter.lower()
        res.rows = [r for r in res.rows if f in str(r[idx]).lower()]
    out = result(res)
    out["database"] = backend().display_name
    if unknown and allowlist.enabled():
        shown = ", ".join(unknown[:20]) + (f" and {len(unknown) - 20} more" if len(unknown) > 20 else "")
        out["notes"] = [*out.get("notes", []),
                        f"{len(unknown)} table(s) are not in the UMS schema igel-mcp knows "
                        f"({allowlist.VERSION}) and cannot be read: {shown}"]
    return out


@tool
@safe
def db_describe_table(table: str) -> dict[str, Any]:
    """The structure of one UMS database table: columns with type and whether
    igel-mcp may read them, the primary key, and the foreign keys in both
    directions. table is the table name, find it with db_schema_map or
    db_find_columns. Columns igel-mcp cannot read, such as those holding
    secrets, are marked. Use it before writing a db_query against a table."""
    from igel_mcp import allowlist

    out = backend().describe_table(table)
    if allowlist.enabled():
        known = allowlist.known_columns([out.get("table", table)])
        if not allowlist.is_known_table(str(out.get("table", table))):
            out["notes"] = [*out.get("notes", []),
                            f"This table is not in the UMS schema igel-mcp knows ({allowlist.VERSION}) "
                            "and cannot be read"]
        for col in out.get("columns", []):
            if str(col.get("column_name", "")).lower() not in known:
                col["readable"] = False
                col["known"] = False
    return out


@tool
@safe
def db_find_columns(keyword: str) -> dict[str, Any]:
    """Find tables and columns whose name contains the keyword."""
    return result(backend().find_columns(keyword))


@tool
@safe
def db_sample_rows(table: str, limit: int = 10) -> dict[str, Any]:
    """A few rows of one table (at most 50), readable columns only, secrets masked."""
    from igel_mcp import allowlist

    if allowlist.enabled() and not allowlist.is_known_table(table.strip()):
        raise ToolError(str(allowlist._unknown_table(table.strip())))
    _personal_tables_off([table.strip().split(".")[-1]])
    res = backend().sample_rows(table, max(1, int(limit)))
    if allowlist.enabled():
        hidden = allowlist.hide_unknown(res.columns, res.rows, allowlist.known_columns([table.strip()]))
        if hidden:
            res.notes.append(allowlist.hidden_note(hidden))
    return result(res, table=table)


@tool
@safe
def db_query(sql: str, max_rows: int = 200) -> dict[str, Any]:
    """Run one read-only SELECT against the UMS database. Write the SQL in the
    dialect named in the result field database: PostgreSQL, Apache Derby
    (FETCH FIRST n ROWS ONLY) or Microsoft SQL Server (T-SQL, TOP n, no LIMIT).
    db_list_tables names it too. Tables are found without schema prefix. Only a single SELECT passes, writes and
    server functions are rejected, a statement timeout and a row cap apply,
    secrets are masked."""
    from sqlglot import exp

    from igel_mcp import allowlist

    b = backend()
    tree = check_select(sql, b.dialect, secret_columns=not b.column_lock)
    allowed = None
    if allowlist.enabled():
        schema = getattr(getattr(b, "cfg", None), "schema", "") or "rmlogin"
        allowed = allowlist.check(tree, schema)
    tables = sorted({t.name.lower() for t in tree.find_all(exp.Table)})
    _personal_tables_off(tables)
    res = b.run(sql, max_rows=max_rows, tables=tables)
    if allowed is not None:
        hidden = allowlist.hide_unknown(res.columns, res.rows, allowed)
        if hidden:
            res.notes.append(allowlist.hidden_note(hidden))
    return result(res, database=b.display_name)


def _schema_map_text() -> str:
    try:
        return resources.files("igel_mcp").joinpath("docs", SCHEMA_MAP_FILE).read_text("utf-8")
    except (FileNotFoundError, ModuleNotFoundError, NotADirectoryError):
        repo = Path(__file__).resolve().parents[2] / "docs" / SCHEMA_MAP_FILE
        return repo.read_text("utf-8")


@tool
def db_schema_map() -> str:
    """The schema map: which UMS tables hold devices, directories, profiles,
    settings, apps, licenses, logins and views, how they join, which columns
    hold secrets, and tested example queries. Read this before db_query."""
    return _schema_map_text()


@server.resource("igel://schema-map", name="UMS schema map", mime_type="text/markdown",
                 description="UMS database schema map for igel-mcp")
def schema_map_resource() -> str:
    return _schema_map_text()


# -- IMI ------------------------------------------------------------------------

@tool
@safe
def imi_list_devices(name: str | None = None, directory: str | None = None,
                     os_version: str | None = None, with_details: bool = False,
                     max_rows: int | None = None) -> dict[str, Any]:
    """List devices through the IMI, limited to what the configured UMS account may
    see: name, IP, IGEL OS version and directory path. Filters: part of the
    name, part of the directory path, exact OS version. with_details adds last
    contact, last boot and device type (slower). When the database is configured
    and permissions do not matter, prefer ums_list_devices, it also filters by
    online state."""
    r = imi_reader()
    return imi.list_devices(r, name, directory, os_version, with_details, _imi_cap(max_rows))


@tool
@safe
def imi_get_device(identifier: str, check_online: bool = False) -> dict[str, Any]:
    """Everything the IMI returns for one device, within the UMS account's
    permissions: hardware details, network adapters, custom device attributes
    and the profiles in priority order. identifier is the device name, tcid,
    MAC, unit ID or IP. check_online adds a live check that contacts the device.
    With the database configured, ums_get_device adds apps, licenses and the
    settings changed on the device."""
    return imi.get_device(imi_reader(), identifier, check_online)


@tool
@safe
def imi_device_online(identifier: str) -> dict[str, Any]:
    """Live check whether one device is online right now. The UMS contacts the
    device, this takes about a second. Only for one device at a time."""
    return imi.device_online(imi_reader(), identifier)


@tool
@safe
def imi_device_profiles(identifier: str) -> dict[str, Any]:
    """The profiles that apply to one device, in the priority order the UMS itself
    computes (position 0 wins), each with whether it is assigned to the device
    directly or comes from a directory. identifier is the device name, tcid,
    MAC, unit ID or IP. Use it for "which profile wins on this device" and when
    two profiles set the same thing. It lists profiles, not their values: for
    the value that applies use ums_effective_settings."""
    return imi.device_profiles(imi_reader(), identifier)


@tool
@safe
def imi_directory_tree(include_profiles: bool = False) -> dict[str, Any]:
    """Device directory tree through the IMI, limited to what the UMS account may
    see: id, path, depth and the number of devices directly in each directory.
    include_profiles adds the profiles assigned to each directory (one request
    per directory, slower on large trees). With the database configured,
    ums_directory_tree returns totals and profiles in one query."""
    return imi.directory_tree(imi_reader(), include_profiles)


@tool
@safe
def imi_devices_in_directory(directory: str, include_subdirectories: bool = True,
                             max_rows: int | None = None) -> dict[str, Any]:
    """Devices in one device directory through the IMI, limited to what the UMS
    account may see. directory is the directory id (dirid), the full path (for
    example Lab/Office) or a directory name when it is unique. Includes all
    directories below by default, set include_subdirectories to false for the
    directory alone. max_rows limits the list. With the database configured and
    permissions not a concern, prefer ums_devices_in_directory."""
    r = imi_reader()
    return imi.devices_in_directory(r, directory, include_subdirectories, _imi_cap(max_rows))


@tool
@safe
def imi_list_profiles() -> dict[str, Any]:
    """All profiles through the IMI, limited to what the UMS account may see: id,
    name, the firmware they are based on and whether each is a master profile.
    Takes no arguments. With the database configured, prefer ums_list_profiles,
    it also shows where each profile is assigned."""
    return imi.list_profiles(imi_reader())


@tool
@safe
def imi_profile_assignments(profile: str) -> dict[str, Any]:
    """Where one profile is assigned, through the IMI: the devices it is assigned
    to directly and the directories. profile is the profile name or id. A name
    that matches several profiles returns the candidates instead. Use it before
    changing a profile to see what it touches. With the database configured,
    ums_profile_usage gives this view for all profiles at once, with device
    counts."""
    return imi.profile_assignments(imi_reader(), profile)


@tool
@safe
def imi_list_firmwares() -> dict[str, Any]:
    """Firmware versions the UMS knows, through the IMI: product, version and type,
    each with the number of devices on it. Takes no arguments. With the database
    configured, ums_os_versions also shows how many of those devices are online,
    and ums_version_spread adds the app versions."""
    return imi.list_firmwares(imi_reader())


@tool
@safe
def imi_login_history(device_name: str | None = None, max_rows: int | None = None) -> dict[str, Any]:
    """User logins on devices as the IMI reports them, optionally for one device."""
    r = imi_reader()
    return imi.login_history(r, device_name, _imi_cap(max_rows))


@tool
@safe
def imi_assets(history: bool = False, search: str | None = None,
               max_rows: int | None = None) -> dict[str, Any]:
    """Asset inventory (peripherals such as monitors, USB and Bluetooth devices),
    or its change history. search filters on any text in an entry."""
    r = imi_reader()
    return imi.assets(r, history, search, _imi_cap(max_rows))


# -- Entry point --------------------------------------------------------------

def _sources() -> tuple[bool, bool]:
    """(database configured, IMI configured). Config errors count as
    configured, so the tools stay and report the error."""
    def configured(loader: Callable[[], Any]) -> bool:
        try:
            return loader() is not None
        except ConfigError:
            return True
    return configured(load_db_config), configured(lambda: load_imi_config(require_account=False))


async def _list_tools_for_client() -> Any:
    """tools/list without the database tools for a permission-bound client."""
    tools = await _list_all_tools()
    try:
        mode = _mode()
    except ToolError:
        return []   # server mode without a client mode: show nothing
    if mode == "imi":
        tools = [t for t in tools if not _is_db_tool(t.name)]
    return tools


_list_all_tools = server.list_tools
server.list_tools = _list_tools_for_client  # type: ignore[method-assign]


#: tools that stay off until IGEL_MCP_ENABLE_TOOLS names them: they return
#: personal data (which user signed in on which device, and when)
DEFAULT_OFF = frozenset({"ums_login_history", "imi_login_history"})
#: tables that hold that data. While ums_login_history is off, the free
#: database tools do not read them either.
PERSONAL_TABLES = frozenset({"tclogin"})


def _names(var: str) -> set[str]:
    return {n.strip() for n in os.environ.get(var, "").replace(";", ",").split(",") if n.strip()}


def switched_off() -> set[str]:
    """Tools that are not offered: IGEL_MCP_DISABLE_TOOLS, plus the tools that
    are off by default unless IGEL_MCP_ENABLE_TOOLS names them."""
    return (set(DEFAULT_OFF) - _names("IGEL_MCP_ENABLE_TOOLS")) | _names("IGEL_MCP_DISABLE_TOOLS")


def _personal_tables_off(tables: Any) -> None:
    """Refuse a free read of the login tables while the login history is off."""
    if "ums_login_history" not in switched_off():
        return
    hit = sorted({str(t).lower() for t in tables} & PERSONAL_TABLES)
    if hit:
        raise ToolError(f"{', '.join(hit)} holds the login history, which user signed in on which device. "
                        "That is personal data and off by default. The admin switches it on with "
                        "IGEL_MCP_ENABLE_TOOLS=ums_login_history (setup wizard: Login history).")


def _select_tools() -> None:
    db_on, imi_on = _sources()       # also reads the settings file into the environment
    for name in switched_off():
        try:
            server.remove_tool(name)
        except Exception:            # an unknown name in the setting, or already removed
            pass
    # local permission-bound mode: no database tools at all. In server mode the
    # client token decides per call.
    if not in_server_mode() and _mode() == "imi":
        db_on = False
    if not (db_on or imi_on):
        return  # keep everything, each tool explains what to configure
    for tool in list(server._tool_manager.list_tools()):
        name = tool.name
        if (name.startswith(("ums_", "db_")) and not db_on) or (name.startswith("imi_") and not imi_on):
            server.remove_tool(name)


def _check() -> int:
    db_on, imi_on = _sources()
    if not (db_on or imi_on):
        print(f"igel-mcp {__version__}: nothing configured, set IGEL_MCP_DB_* and/or "
              f"IGEL_MCP_IMI_*", file=sys.stderr)
        return 1
    rc = 0
    if db_on:
        try:
            b = backend()
            rec = b.known("ums_summary").as_records()[0]
            print(f"igel-mcp {__version__}: connected to {b.product_name or b.display_name}, UMS schema "
                  f"{rec['schema_version']}, {rec['devices']} devices, "
                  f"{rec['devices_connected']} connected", file=sys.stderr)
            from igel_mcp import schemacheck

            if schemacheck.mode() != "off" and not schemacheck.is_tested(rec["schema_version"]):
                strict = schemacheck.mode() == "strict"
                found = str(rec["schema_version"]) if rec["schema_version"] else None
                text = (schemacheck.refusal if strict else schemacheck.warning)(found, __version__)
                print(f"igel-mcp {__version__}: {text}", file=sys.stderr)
                rc = 1 if strict else rc
        except (ToolError, DatabaseError) as exc:
            print(f"igel-mcp {__version__}: database check failed: {exc}", file=sys.stderr)
            rc = 1
    if imi_on:
        try:
            r = imi_reader()
            n = len(imi.devices(r))
            fws = len(imi.firmwares(r))
            print(f"igel-mcp {__version__}: IMI at {_imi.cfg.url} answers, logged in as "
                  f"{_imi.cfg.user}, {n} devices, {fws} firmware versions", file=sys.stderr)
        except (ToolError, ImiError) as exc:
            print(f"igel-mcp {__version__}: IMI check failed: {exc}", file=sys.stderr)
            rc = 1
    env_file = os.environ.get("IGEL_MCP_ENV_FILE", "").strip()
    if env_file:
        from igel_mcp.credstore import plaintext_secrets, store_kind

        plain = plaintext_secrets(env_file)
        if plain and store_kind() != "none":
            print(f"igel-mcp {__version__}: {', '.join(plain)} in plain text in {env_file}: "
                  f"move them to the secret store with igel-mcp --env-file \"{env_file}\" secret import",
                  file=sys.stderr)
    return rc


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="igel-mcp", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Without a command igel-mcp runs as a local MCP server over stdio.")
    parser.add_argument("--check", action="store_true",
                        help="test the configured database and IMI connections and exit")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--env-file", metavar="PATH",
                        help="KEY=value settings file, same as IGEL_MCP_ENV_FILE (for scheduled tasks)")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("serve", help="server mode: MCP over HTTPS with client tokens (IGEL_MCP_HTTP_*)")
    p_connect = sub.add_parser("connect", help="stdio bridge to an igel-mcp server in server mode")
    p_connect.add_argument("url", nargs="?", help="server URL, default IGEL_MCP_CONNECT_URL")
    p_token = sub.add_parser("token", help="client tokens for server mode")
    tsub = p_token.add_subparsers(dest="token_command", required=True)
    p_new = tsub.add_parser("new", help="create a token for one client")
    p_new.add_argument("name", help="client name, shown in the server log")
    p_new.add_argument("--imi", action="store_true",
                       help="permission-bound: IMI tools only, under the UMS account the client sends")
    p_new.add_argument("--days", type=int, default=0,
                       help="the token ends after this many days, default: no end date")
    p_hash = tsub.add_parser("hash", help="server entry for an existing token read from stdin")
    p_hash.add_argument("name")
    p_client = sub.add_parser("client", help="this PC as a client of an igel-mcp server")
    csub = p_client.add_subparsers(dest="client_command", required=True)
    p_imp = csub.add_parser(
        "import", help="import a client file without the wizard window, for scripts and software deployment",
        description="Imports a client file (.igelmcp): stores the token in the secret store of the current "
                    "user, writes the settings, registers igel-mcp in the AI apps and deletes the file. "
                    "Run it as the user who will use igel-mcp, not as SYSTEM. The passphrase is read from "
                    "IGEL_MCP_CLIENT_PASSPHRASE, from stdin with --passphrase-stdin, or asked for. "
                    "It is never an argument.")
    p_imp.add_argument("file", help="the client file from the igel-mcp admin")
    p_imp.add_argument("--accept-risk", action="store_true",
                       help="required: you have read the own-risk notice (README, License and disclaimer)")
    p_imp.add_argument("--apps", default="found",
                       help="AI apps to register: found (default, every app found on this PC), none, "
                            "or ids separated by commas, for example claude")
    p_imp.add_argument("--passphrase-stdin", action="store_true", help="read the passphrase as one line from stdin")
    p_imp.add_argument("--ums-user", default="", help="permission-bound client: the person's UMS account, "
                                                     "its password in IGEL_MCP_CLIENT_UMS_PASSWORD")
    p_imp.add_argument("--no-test", action="store_true", help="import without the connection test")
    p_clean = sub.add_parser(
        "cleanup", help="take igel-mcp off this machine: AI app entries, and on request data and server mode",
        description="Removes the igel entry from the AI apps of the current user. With --data also this "
                    "user's stored token and passwords, settings and logs. With --server also the Windows "
                    "service and the firewall rule of server mode (run as administrator), and together "
                    "with --data the folder %ProgramData%\\igel-mcp. The uninstaller removes the AI app "
                    "entries, the service and the firewall rule by itself, data stays unless you run "
                    "this with --data before uninstalling.")
    p_clean.add_argument("--data", action="store_true", help="also stored token and passwords, settings and logs")
    p_clean.add_argument("--server", action="store_true", help="also the service and firewall rule of server mode")
    p_clean.add_argument("--no-apps", action="store_true", help="leave the AI app entries")
    p_clean.add_argument("--yes", action="store_true", help="do not ask before removing data")
    p_service = sub.add_parser("service", help="Windows service for server mode (packaged igel-mcp.exe)")
    p_service.add_argument("action", choices=["install", "start", "stop", "status", "remove", "run"])
    p_service.add_argument("--start", action="store_true", help="with install: start the service afterwards")
    p_sql = sub.add_parser("sql", help="setup script for the read-only database user")
    p_sql.add_argument("db_type", choices=["mssql", "postgres", "derby"])
    p_sql.add_argument("--database", help="SQL Server: fill in the UMS database name")
    p_sql.add_argument("--schema", help="SQL Server and PostgreSQL: fill in the UMS schema name")
    p_sql.add_argument("--login", help="SQL Server and PostgreSQL: another name than mcp_reader for the "
                                       "read-only login, one per installation (for example mcp_reader_pc01)")
    p_sql.add_argument("--deny-only", action="store_true",
                       help="SQL Server: only the secret column locks, to run again after a UMS update")
    p_sql.add_argument("-o", "--output", metavar="FILE", help="write to FILE (UTF-8) instead of the screen")
    p_odbc = sub.add_parser("odbc", help="Microsoft ODBC Driver 18 for SQL Server: status or install")
    p_odbc.add_argument("action", choices=["status", "install"])
    sub.add_parser("configure", help="the setup wizard (a window): database, IMI, Claude Desktop")
    p_secret = sub.add_parser("secret", help="passwords and tokens in the secret store, not in the settings file")
    ssub = p_secret.add_subparsers(dest="secret_command", required=True)
    p_set = ssub.add_parser("set", help="store a secret, asked for without echo (or one line on stdin)")
    p_set.add_argument("key", help="for example IGEL_MCP_DB_PASSWORD")
    p_set.add_argument("--stdin", action="store_true", help="read the value from stdin, for scripts")
    p_del = ssub.add_parser("delete", help="remove a stored secret")
    p_del.add_argument("key")
    p_list = ssub.add_parser("list", help="names of the stored secrets, never the values")
    p_imp = ssub.add_parser("import", help="move the secrets of the settings file (--env-file) into the store")
    for p in (p_set, p_del, p_list, p_imp):
        p.add_argument("--machine", action="store_true",
                       help="the machine store of the Windows service instead of your Credential Manager")
    args = parser.parse_args(argv)
    if args.env_file:
        os.environ["IGEL_MCP_ENV_FILE"] = args.env_file
    mode = os.environ.get("IGEL_MCP_MODE", "full").strip().lower() or "full"
    if mode not in ("full", "imi"):
        print(f"igel-mcp: IGEL_MCP_MODE must be full or imi, got {mode!r}", file=sys.stderr)
        sys.exit(2)
    if args.check:
        sys.exit(_check())
    if args.command == "serve":
        from igel_mcp.serve import run_serve

        sys.exit(run_serve())
    if args.command == "connect":
        from igel_mcp.connect import run_connect

        sys.exit(run_connect(args.url))
    if args.command == "token":
        sys.exit(_token(args))
    if args.command == "client":
        sys.exit(_client_import(args))
    if args.command == "cleanup":
        sys.exit(_cleanup(args))
    if args.command == "service":
        sys.exit(_service(args))
    if args.command == "sql":
        sys.exit(_sql(args))
    if args.command == "secret":
        sys.exit(_secret(args))
    if args.command == "odbc":
        from igel_mcp import odbcdriver

        if args.action == "status":
            ok = odbcdriver.installed()
            print(f"{odbcdriver.DRIVER}: {'installed' if ok else 'not installed'}")
            sys.exit(0 if ok else 1)
        ok, msg = odbcdriver.install(progress=lambda t: print(t + "..."))
        print(msg, file=sys.stdout if ok else sys.stderr)
        sys.exit(0 if ok else 1)
    if args.command == "configure":
        try:
            import webview  # noqa: F401  (pywebview, part of the Windows install)

            from igel_mcp.wizard_web import main as wizard_main
        except ImportError as exc:
            print(f"igel-mcp configure: the wizard needs pywebview ({exc}). On Linux and macOS install "
                  "igel-mcp[web], or set up with the env file: https://igel-mcp.com/docs/setup-by-hand/",
                  file=sys.stderr)
            sys.exit(2)
        wizard_main()
        sys.exit(0)
    _select_tools()
    server.run("stdio")


def _service(args: argparse.Namespace) -> int:
    from igel_mcp import winservice as ws

    try:
        if args.action == "run":
            return ws.run()
        action = {"install": lambda: ws.install(start=args.start), "start": ws.start_service,
                  "stop": ws.stop_service, "status": ws.status, "remove": ws.remove}[args.action]
        print(action())
        return 0
    except ws.ServiceError as exc:
        print(f"igel-mcp service: {exc}", file=sys.stderr)
        return 2


def _secret(args: argparse.Namespace) -> int:
    from igel_mcp import credstore as cs

    try:
        store = cs.open_store("machine" if args.machine else None)
        if store is None:
            print("igel-mcp secret: no secret store on this system, keep the settings file readable "
                  "only for the account that runs igel-mcp (chmod 600)", file=sys.stderr)
            return 2
        if args.secret_command == "list":
            names = store.keys()
            print(f"{store.name}: " + (", ".join(names) if names else "no igel-mcp secrets"))
            return 0
        if args.secret_command == "import":
            path = os.environ.get("IGEL_MCP_ENV_FILE", "").strip()
            if not path:
                print("igel-mcp secret import: name the settings file with --env-file", file=sys.stderr)
                return 2
            moved = cs.import_env_file(path, store)
            print(f"igel-mcp secret: moved {', '.join(moved) if moved else 'nothing'} from {path} "
                  f"to {store.name}", file=sys.stderr)
            return 0
        key = cs.check_key(args.key)
        if args.secret_command == "delete":
            gone = store.delete(key)
            print(f"igel-mcp secret: {key} {'removed' if gone else 'was not stored'}", file=sys.stderr)
            return 0
        if args.stdin:
            value = sys.stdin.readline().rstrip("\r\n")
        else:
            import getpass

            value = getpass.getpass(f"{key}: ")
            if value != getpass.getpass(f"{key} again: "):
                print("igel-mcp secret: the two entries differ, nothing stored", file=sys.stderr)
                return 2
        if not value:
            print("igel-mcp secret: empty value, nothing stored", file=sys.stderr)
            return 2
        store.set(key, value)
        print(f"igel-mcp secret: {key} stored in {store.name}", file=sys.stderr)
        return 0
    except (cs.StoreError, OSError) as exc:
        print(f"igel-mcp secret: {exc}", file=sys.stderr)
        return 2


def _sql(args: argparse.Namespace) -> int:
    from igel_mcp.sqlscripts import ScriptError, needs_password, render

    try:
        text = render(args.db_type, args.database, args.schema, args.deny_only, args.login)
    except (ScriptError, OSError) as exc:
        print(f"igel-mcp sql: {exc}", file=sys.stderr)
        return 2
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"igel-mcp sql: written to {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(text)
    left = [p for p in ("<database>", "<schema>") if p in text]
    if left:
        print(f"igel-mcp sql: still to replace: {', '.join(left)}", file=sys.stderr)
    if needs_password(text):
        print("igel-mcp sql: replace <choose a password> in the file before you run it", file=sys.stderr)
    return 0


def _cleanup(args: argparse.Namespace) -> int:
    from igel_mcp import cleanup

    if args.data and not args.yes:
        if sys.stdin is None or not sys.stdin.isatty():
            print("igel-mcp cleanup --data removes stored passwords and settings: add --yes to confirm",
                  file=sys.stderr)
            return 2
        if input("Remove stored token and passwords, settings and logs? [y/N] ").strip().lower() not in ("y", "yes"):
            print("nothing removed")
            return 0
    done = cleanup.run(with_apps=not args.no_apps, data=args.data, with_server=args.server)
    print("\n".join(done) if done else "nothing to remove")
    return 0


def _client_import(args: argparse.Namespace) -> int:
    import getpass

    from igel_mcp import clientimport as ci

    if not args.accept_risk:
        print("igel-mcp is used at your own risk, without warranty or support (README, License and "
              "disclaimer). Add --accept-risk to confirm that you have read it.", file=sys.stderr)
        return 2
    ask = getpass.getpass if sys.stdin is not None and sys.stdin.isatty() and not args.passphrase_stdin else None
    passphrase = ci.passphrase_from(stdin=sys.stdin if args.passphrase_stdin else None, ask=ask)
    try:
        done = ci.run(args.file, passphrase, apps=args.apps, ums_user=args.ums_user,
                      ums_password=os.environ.get(ci.UMS_PASSWORD_ENV, ""), test=not args.no_test)
    except ci.ImportFailed as exc:
        print(f"igel-mcp client import: {exc}", file=sys.stderr)
        return 1
    print("\n".join(done))
    print("Restart the AI apps so they load igel-mcp.")
    return 0


def _token(args: argparse.Namespace) -> int:
    from igel_mcp.tokens import NAME, new_token, token_hash

    if not NAME.match(args.name):
        print("client name: 1 to 40 letters, digits, dot, dash or underscore", file=sys.stderr)
        return 2
    if args.token_command == "hash":
        token = sys.stdin.readline().strip()
        print(f"{args.name}:{token_hash(token)}")
        return 0
    import datetime as dt

    days = int(getattr(args, "days", 0) or 0)
    if days < 0 or days > 3650:
        print("--days: 1 to 3650", file=sys.stderr)
        return 2
    until = dt.date.today() + dt.timedelta(days=days) if days else None
    token, entry = new_token(args.name, "imi" if getattr(args, "imi", False) else "full", until)
    print(f"Client token for {args.name}, shown once. Give it to the client only:\n"
          f"  IGEL_MCP_CONNECT_TOKEN={token}\n\n"
          f"Add this entry to IGEL_MCP_HTTP_TOKENS on the server (comma separated):\n"
          f"  {entry}")
    return 0


if __name__ == "__main__":
    main()
