"""Fleet-wide overviews: how far each profile reaches, and which versions run.

Pure functions over plain rows, the queries are the fleet_ ones of the query
catalogs.
"""

from __future__ import annotations

import re
from typing import Any


def profile_usage(
    profiles: list[dict[str, Any]],
    devices: list[dict[str, Any]],
    dirs: list[dict[str, Any]],
    device_dirs: list[dict[str, Any]],
    direct_profiles: list[dict[str, Any]],
    dir_profiles: list[dict[str, Any]],
    *,
    paths: dict[int, str],
    max_items: int = 10,
) -> dict[str, Any]:
    """Per profile: devices it is assigned to directly, devices it reaches
    through a directory, and the directories it is assigned to."""
    cap = max(1, max_items)
    name_of = {d["tcid"]: d["name"] for d in devices}
    parent = {d["dirid"]: d["memberof"] for d in dirs}

    # every directory above a device, itself included
    above: dict[int, set[int]] = {}
    for r in device_dirs:
        if r["tcid"] not in name_of:
            continue
        cur, seen = r["dirid"], above.setdefault(r["tcid"], set())
        while cur in parent and cur not in seen:
            seen.add(cur)
            cur = parent[cur]

    in_dir: dict[int, set[int]] = {}
    for tcid, chain in above.items():
        for dirid in chain:
            in_dir.setdefault(dirid, set()).add(tcid)

    direct: dict[Any, set[int]] = {}
    for r in direct_profiles:
        if r["tcid"] in name_of:
            direct.setdefault(r["profileid"], set()).add(r["tcid"])
    assigned_dirs: dict[Any, list[int]] = {}
    for r in dir_profiles:
        if r["dirid"] in parent:
            assigned_dirs.setdefault(r["profileid"], []).append(r["dirid"])

    rows = []
    for p in profiles:
        pid = p["profileid"]
        own = direct.get(pid, set())
        through: set[int] = set()
        for dirid in assigned_dirs.get(pid, []):
            through |= in_dir.get(dirid, set())
        row: dict[str, Any] = {
            "profile": p["name"],
            "devices_reached": len(own | through),
            "direct": len(own),
            "through_directories": len(through),
        }
        dir_names = sorted(paths.get(d, str(d)) for d in assigned_dirs.get(pid, []))
        if dir_names:
            row["directories"] = dir_names[:cap]
            if len(dir_names) > cap:
                row["more_directories"] = len(dir_names) - cap
        if own:
            names = sorted((name_of[t] for t in own), key=str.lower)
            row["direct_devices"] = names[:cap]
            if len(names) > cap:
                row["more_direct_devices"] = len(names) - cap
        rows.append(row)
    rows.sort(key=lambda r: (-r["devices_reached"], r["profile"].lower()))
    return {
        "devices_total": len(devices),
        "profiles_total": len(profiles),
        "profiles_reaching_no_device": sum(1 for r in rows if not r["devices_reached"]),
        "profiles": rows,
        "notes": [
            "devices_reached counts each device once, also when the profile reaches it directly "
            "and through a directory.",
            "A profile can be assigned and still reach no device, when its directories are empty.",
            "Reaching a device does not mean every setting of the profile applies there, a profile "
            "closer to the device wins. ums_effective_settings shows that per device.",
        ],
    }


def _version_key(version: Any) -> tuple:
    return tuple(int(p) if p.isdigit() else p for p in re.split(r"(\d+)", str(version or "")))


def _spread(per_device: dict[int, Any], name_of: dict[int, str], cap: int) -> dict[str, Any]:
    counts: dict[Any, int] = {}
    for version in per_device.values():
        counts[version] = counts.get(version, 0) + 1
    ordered = sorted(counts, key=lambda v: (-counts[v], tuple(-x if isinstance(x, int) else 0
                                                              for x in _version_key(v))))
    out: dict[str, Any] = {"versions": [{"version": v, "devices": counts[v]} for v in ordered]}
    if len(ordered) > 1:
        main = ordered[0]
        others = sorted(((name_of.get(t, str(t)), v) for t, v in per_device.items() if v != main),
                        key=lambda x: x[0].lower())
        out["most_common"] = main
        out["on_another_version"] = {"count": len(others),
                                     "devices": [{"device": n, "version": v} for n, v in others[:cap]]}
    return out


def version_spread(
    device_os: list[dict[str, Any]],
    device_apps: list[dict[str, Any]],
    *,
    max_devices: int = 20,
) -> dict[str, Any]:
    """Rows: device_os (tcid, name, os_version), device_apps (tcid, app_name,
    app_version)."""
    cap = max(1, max_devices)
    name_of = {r["tcid"]: r["name"] for r in device_os}
    os_part = _spread({r["tcid"]: r["os_version"] for r in device_os}, name_of, cap)

    per_app: dict[str, dict[int, Any]] = {}
    several: dict[str, set[int]] = {}
    for r in device_apps:
        if r["tcid"] not in name_of:
            continue
        held = per_app.setdefault(r["app_name"], {})
        if r["tcid"] in held and held[r["tcid"]] != r["app_version"]:
            several.setdefault(r["app_name"], set()).add(r["tcid"])
            if _version_key(r["app_version"]) < _version_key(held[r["tcid"]]):
                continue
        held[r["tcid"]] = r["app_version"]

    apps = []
    for app in sorted(per_app, key=str.lower):
        row: dict[str, Any] = {"app": app, "devices": len(per_app[app])}
        row.update(_spread(per_app[app], name_of, cap))
        if len(per_app[app]) < len(name_of):
            row["devices_without"] = len(name_of) - len(per_app[app])
        if app in several:
            row["devices_holding_several_versions"] = len(several[app])
        apps.append(row)
    apps.sort(key=lambda r: (len(r["versions"]) < 2, r["app"].lower()))
    return {
        "devices_total": len(device_os),
        "os": os_part,
        "apps_total": len(apps),
        "apps_with_several_versions": sum(1 for r in apps if len(r["versions"]) > 1),
        "apps": apps,
        "notes": [
            "most_common is the version on the most devices, on_another_version lists the rest. "
            "Whether the common version is the wanted one is for the admin to say.",
            "devices_without: devices that do not hold the app at all, which can be on purpose.",
            "A device that holds several versions of an app counts with its highest one.",
        ],
    }
