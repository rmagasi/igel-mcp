"""Fleet-wide report of settings stored on devices themselves.

Answers "which devices carry configuration that does not come from a
profile". A setting stored on a device is either active or overridden by a
profile, by the same priority rules as effective.py. The report groups by
setting first, because in a real fleet the same few settings repeat on
many devices.

Pure functions over plain rows, the queries live in the query catalogs
(names starting with fleet_).
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from igel_mcp.effective import Assignment, order_assignments
from igel_mcp.masking import mask_setting_value

# A row in thinclientsettings is one of three things, and the rows look alike:
#
# - made by a person: a setting that sits on a configuration page of the Setup
#   or the Web App. This is what the report is for.
# - device-specific by nature: host name, IP address, touchscreen calibration.
#   The UMS lists these classes in its table machinespecific. The ones on no
#   configuration page are what the device writes about itself: detected
#   graphics driver, last logged-on user.
# - written by the system: on no configuration page, for example
#   x.drivers.currentdriver (hardware detection) or system.default_apps.browser,
#   which follows from the app that is made the default browser. With a profile
#   that sets app.edge.mimetype.default_browser the Web App shows "Default
#   browser" as locked by that profile, while the row sits on the device.
#
# The configuration pages come from app_confdlg_info.pagedesc, one JSON text per
# app version. Observed on UMS 12.15.100, not documented by IGEL.
DEVICE_SPECIFIC = "device-specific by nature"
DEVICE_WRITTEN = "written by the device (hardware or state), on no configuration page"
NOT_ON_A_PAGE = "written by the system, on no configuration page"
KNOWN_LIST = "written by the system (short built-in list)"

#: Fallback when the configuration pages cannot be read.
KNOWN_SYSTEM_WRITTEN = frozenset({
    "x.drivers.currentdriver",
    "system.default_apps.browser",
})

# every quoted string that looks like a setting class: words joined by dots
_CLASS_LIKE = re.compile(r'"([A-Za-z0-9_%-]+(?:[.][A-Za-z0-9_%-]+)+)"')


def as_text(value: Any) -> str | None:
    """The text of a pagedesc cell, whatever the driver returned."""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).decode("utf-8", "replace")
    return None


def classes_on_pages(text: str | None) -> frozenset[str]:
    """Setting classes named anywhere in one page description."""
    return frozenset(_CLASS_LIKE.findall(text or ""))


def classify(classes: Any, machine_specific: set[str],
             on_pages: set[str] | frozenset[str] | None) -> dict[str, str]:
    """Why a setting class is not counted as made by a person. Classes that
    are missing from the result count as made by a person. on_pages is None
    when the configuration pages could not be read."""
    out: dict[str, str] = {}
    for cls in classes:
        if cls in machine_specific:
            on_a_page = on_pages is None or cls in on_pages or "%" in cls
            out[cls] = DEVICE_SPECIFIC if on_a_page else DEVICE_WRITTEN
        elif on_pages is None:
            if cls in KNOWN_SYSTEM_WRITTEN:
                out[cls] = KNOWN_LIST
        elif cls not in on_pages and "%" not in cls:
            # instance settings (%) can sit on a generic instance page under
            # another name, so a miss proves nothing for them: they stay listed
            out[cls] = NOT_ON_A_PAGE
    return out

VALUE_SAMPLES = 5


class ReportError(ValueError):
    """The request cannot be answered as asked. The message is for the user."""


def directory_paths(dirs: list[dict[str, Any]]) -> dict[int, str]:
    """Full path per directory id, cycles are cut."""
    by_id = {d["dirid"]: d for d in dirs}
    paths: dict[int, str] = {}

    def path(dirid: int, seen: frozenset = frozenset()) -> str:
        if dirid in paths:
            return paths[dirid]
        d = by_id[dirid]
        parent = d["memberof"]
        if parent in by_id and parent not in seen:
            p = path(parent, seen | {dirid}) + "/" + d["name"]
        else:
            p = d["name"]
        paths[dirid] = p
        return p

    for dirid in by_id:
        path(dirid)
    return paths


def resolve_directory(directory: str, paths: dict[int, str]) -> int:
    """Directory id for a full path, a unique name or an id."""
    key = directory.strip().strip("/")
    match = [d for d, p in paths.items() if str(d) == key or p.lower() == key.lower()]
    if not match:
        match = [d for d, p in paths.items() if p.rsplit("/", 1)[-1].lower() == key.lower()]
    if not match:
        raise ReportError(f"no device directory {directory!r}, see ums_directory_tree")
    if len(match) > 1:
        names = sorted(paths[d] for d in match)
        more = f" and {len(names) - 10} more" if len(names) > 10 else ""
        raise ReportError(f"{directory!r} matches {len(names)} directories: "
                          f"{', '.join(names[:10])}{more}. Use the full path or the dirid")
    return match[0]


def subtree(dirs: list[dict[str, Any]], root: int) -> set[int]:
    children: dict[Any, list[int]] = {}
    for d in dirs:
        children.setdefault(d["memberof"], []).append(d["dirid"])
    out, todo = set(), [root]
    while todo:
        cur = todo.pop()
        if cur in out:
            continue
        out.add(cur)
        todo.extend(children.get(cur, []))
    return out


def _chain(parents: dict[int, Any], start: int) -> list[int]:
    out, cur, seen = [], start, set()
    while cur in parents and cur not in seen:
        seen.add(cur)
        out.append(cur)
        cur = parents[cur]
    return out


def build_report(
    device_settings: list[dict[str, Any]],
    device_dirs: list[dict[str, Any]],
    direct_profiles: list[dict[str, Any]],
    dirs: list[dict[str, Any]],
    dir_profiles: list[dict[str, Any]],
    profile_settings: list[dict[str, Any]],
    device_instances: list[dict[str, Any]] | None = None,
    *,
    devices_total: int | None = None,
    setting_filter: str | None = None,
    directory: str | None = None,
    include_all: bool = False,
    max_devices: int = 50,
    kinds: dict[str, str] | None = None,
    pages_read: bool = False,
) -> dict[str, Any]:
    """Build the report.

    Rows: device_settings (tcid, name, classname, instancenr, pvalue),
    device_dirs (tcid, dirid), direct_profiles (tcid, profileid, name,
    is_master_profile), dirs (dirid, name, memberof), dir_profiles (dirid,
    profileid, name, is_master_profile), profile_settings (profileid,
    classname, instancenr, pvalue), device_instances (tcid, instance_class, n).
    kinds comes from classify(), without it the short built-in list applies.
    """
    if kinds is None:
        kinds = classify({r["classname"] for r in device_settings}, set(), None)
    paths = directory_paths(dirs)
    parents = {d["dirid"]: d["memberof"] for d in dirs}
    names = {d["dirid"]: d["name"] for d in dirs}
    dirs_of: dict[int, list[int]] = {}
    for r in device_dirs:
        dirs_of.setdefault(r["tcid"], []).append(r["dirid"])

    scope: set[int] | None = None
    scope_path = None
    if directory:
        root = resolve_directory(directory, paths)
        scope_path = paths[root]
        inside = subtree(dirs, root)
        scope = {tcid for tcid, ds in dirs_of.items() if inside.intersection(ds)}
        devices_total = len(scope)

    flt = (setting_filter or "").strip().lower()
    per_device: dict[int, list[dict[str, Any]]] = {}
    device_name: dict[int, str] = {}
    for r in device_settings:
        if scope is not None and r["tcid"] not in scope:
            continue
        if flt and flt not in r["classname"].lower():
            continue
        per_device.setdefault(r["tcid"], []).append(r)
        device_name[r["tcid"]] = r["name"]

    by_dir: dict[int, list[dict[str, Any]]] = {}
    for r in dir_profiles:
        by_dir.setdefault(r["dirid"], []).append(r)
    direct: dict[int, list[dict[str, Any]]] = {}
    for r in direct_profiles:
        direct.setdefault(r["tcid"], []).append(r)
    in_profile: dict[tuple[str, int], dict[int, Any]] = {}
    for r in profile_settings:
        in_profile.setdefault((r["classname"], r["instancenr"]), {})[r["profileid"]] = r["pvalue"]

    def assignments(tcid: int) -> list[Assignment]:
        out = [Assignment(r["profileid"], r["name"], bool(r["is_master_profile"]), 0, "device")
               for r in direct.get(tcid, [])]
        for own in dirs_of.get(tcid, []):
            for distance, dirid in enumerate(_chain(parents, own), 1):
                for r in by_dir.get(dirid, []):
                    out.append(Assignment(r["profileid"], r["name"], bool(r["is_master_profile"]),
                                          distance, "directory " + names[dirid]))
        return order_assignments(out)

    agg: dict[str, dict[str, Any]] = {}
    devices: list[dict[str, Any]] = []
    listed: dict[int, dict[str, Any]] = {}
    only_reported = 0
    for tcid in sorted(per_device, key=lambda t: (str(device_name[t]).lower(), t)):
        ordered = assignments(tcid)
        entries = []
        for r in sorted(per_device[tcid], key=lambda r: (r["classname"], r["instancenr"])):
            cls, nr = r["classname"], r["instancenr"]
            value = mask_setting_value(cls, r["pvalue"])
            holders = in_profile.get((cls, nr), {})
            winner = next((a for a in ordered if a.profileid in holders), None)
            a = agg.setdefault(cls, {"devices": set(), "active": 0, "overridden": 0,
                                     "values": Counter(), "by": Counter()})
            a["devices"].add(tcid)
            a["values"][value] += 1
            entry: dict[str, Any] = {"setting": cls, "value": value}
            if nr not in (-1, None):
                entry["instance"] = nr
            if winner:
                a["overridden"] += 1
                a["by"][winner.name] += 1
                entry["status"] = "overridden"
                entry["by"] = f"profile {winner.name} ({winner.via})"
                entry["profile_value"] = mask_setting_value(cls, holders[winner.profileid])
            else:
                a["active"] += 1
                entry["status"] = "active"
            if cls in kinds:
                entry["kind"] = kinds[cls]
            entries.append(entry)
        shown = entries if include_all else [e for e in entries if "kind" not in e]
        if not shown:
            only_reported += 1
            continue
        own = dirs_of.get(tcid, [])
        dev: dict[str, Any] = {"device": device_name[tcid],
                               "directory": paths.get(own[0]) if own else None,
                               "settings": shown}
        devices.append(dev)
        listed[tcid] = dev

    inst_by_device: dict[int, list[dict[str, Any]]] = {}
    for r in device_instances or []:
        if scope is not None and r["tcid"] not in scope:
            continue
        if flt and flt not in str(r["instance_class"]).lower():
            continue
        inst_by_device.setdefault(r["tcid"], []).append(
            {"instance_class": r["instance_class"], "count": r["n"]})
    for tcid, items in inst_by_device.items():
        if tcid in listed:
            listed[tcid]["device_instances"] = items

    settings = []
    for cls, a in agg.items():
        row: dict[str, Any] = {
            "setting": cls, "devices": len(a["devices"]),
            "active": a["active"], "overridden": a["overridden"],
            "values": [{"value": v, "count": n} for v, n in a["values"].most_common(VALUE_SAMPLES)],
        }
        if len(a["values"]) > VALUE_SAMPLES:
            row["more_values"] = len(a["values"]) - VALUE_SAMPLES
        if a["by"]:
            row["overridden_by"] = [{"profile": p, "count": n} for p, n in a["by"].most_common(VALUE_SAMPLES)]
        if cls in kinds:
            row["kind"] = kinds[cls]
        settings.append(row)
    # settings made by a person first, then by spread
    settings.sort(key=lambda r: ("kind" in r, -r["devices"], r["setting"]))

    cap = max(1, max_devices)
    out: dict[str, Any] = {}
    if scope_path:
        out["directory"] = scope_path
    if setting_filter:
        out["setting_filter"] = setting_filter
    if devices_total is not None:
        out["devices_total"] = devices_total
    out["devices_with_device_settings"] = len(per_device)
    if inst_by_device:
        out["devices_with_device_instances"] = len(inst_by_device)
    out["settings"] = settings
    out["devices"] = devices[:cap]
    out["devices_truncated"] = len(devices) > cap
    notes = [
        "A setting stored on a device is active unless an assigned profile sets the same "
        "setting, then the profile wins and the device value is overridden.",
        "Values are stored with angle brackets, <de> means de.",
    ]
    if not include_all:
        notes.append("The device list holds only settings a person can make on a configuration "
                     "page. Settings with a kind (device-specific by nature such as host name or IP "
                     "address, or written by the device or the system) are counted under settings and left out "
                     "of the device list. Set include_all to list them.")
    if only_reported and not include_all:
        notes.append(f"{only_reported} devices carry only such settings and are not listed.")
    if len(devices) > cap:
        notes.append(f"Only the first {cap} of {len(devices)} devices are listed, the settings "
                     "summary covers all. Narrow with directory or setting_filter, or raise max_devices.")
    if pages_read:
        notes.append("What counts as made by a person comes from the UMS itself: the setting is on a "
                     "configuration page of an installed app and not in the UMS list of device-specific "
                     "settings. A setting changed only through the registry page of the Setup is on no "
                     "page and shows as written by the system. Observed behaviour, not documented by IGEL.")
    else:
        notes.append("The configuration pages could not be read from this database, so only a short "
                     "built-in list marks settings written by the system. Expect more settings that "
                     "no person made, above all ones present on nearly every device.")
    notes.append("Not covered: Shared Workplace user profiles, firmware customizations, "
                 "variable substitution in the overriding profile.")
    out["notes"] = notes
    return out
