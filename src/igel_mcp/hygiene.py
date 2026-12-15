"""What is left lying around in a UMS: a fleet-wide hygiene report.

Pure function over plain rows, the queries are the fleet_ ones of the query
catalogs. Nothing here is an error by itself, each list is a place to look.
"""

from __future__ import annotations

from typing import Any


def _capped(items: list[Any], cap: int) -> dict[str, Any]:
    out: dict[str, Any] = {"count": len(items), "items": items[:cap]}
    if len(items) > cap:
        out["more"] = len(items) - cap
    return out


def build(
    profiles: list[dict[str, Any]],
    devices: list[dict[str, Any]],
    dirs: list[dict[str, Any]],
    device_dirs: list[dict[str, Any]],
    direct_profiles: list[dict[str, Any]],
    dir_profiles: list[dict[str, Any]],
    profile_setting_counts: list[dict[str, Any]],
    profile_instance_counts: list[dict[str, Any]],
    app_errors: list[dict[str, Any]],
    *,
    paths: dict[int, str],
    max_items: int = 50,
) -> dict[str, Any]:
    """Rows: profiles (profileid, name), devices (tcid, name), dirs (dirid, name,
    memberof), device_dirs (tcid, dirid), direct_profiles (tcid, profileid),
    dir_profiles (dirid, profileid), profile_setting_counts and
    profile_instance_counts (profileid, n), app_errors (device, app_name,
    app_version, state). paths: full path per directory id."""
    cap = max(1, max_items)
    assigned = {r["profileid"] for r in direct_profiles} | {r["profileid"] for r in dir_profiles}
    filled = {r["profileid"] for r in profile_setting_counts if r["n"]} | \
             {r["profileid"] for r in profile_instance_counts if r["n"]}
    unassigned = sorted(p["name"] for p in profiles if p["profileid"] not in assigned)
    empty = sorted(p["name"] for p in profiles if p["profileid"] not in filled)

    parent = {d["dirid"]: d["memberof"] for d in dirs}
    dirs_of: dict[int, list[int]] = {}
    for r in device_dirs:
        dirs_of.setdefault(r["tcid"], []).append(r["dirid"])

    # a directory counts as used when it or a directory below it holds a device
    used: set[int] = set()
    for own in dirs_of.values():
        for start in own:
            cur, seen = start, set()
            while cur in parent and cur not in seen:
                seen.add(cur)
                used.add(cur)
                cur = parent[cur]
    empty_dirs = sorted(paths.get(d["dirid"], d["name"]) for d in dirs if d["dirid"] not in used)

    profiled_dirs = {r["dirid"] for r in dir_profiles}
    direct = {r["tcid"] for r in direct_profiles}
    without_profile: list[str] = []
    without_dir: list[str] = []
    for dev in devices:
        tcid = dev["tcid"]
        own = dirs_of.get(tcid, [])
        if not own:
            without_dir.append(dev["name"])
        if tcid in direct:
            continue
        inherited = False
        for start in own:
            cur, seen = start, set()
            while cur in parent and cur not in seen and not inherited:
                seen.add(cur)
                inherited = cur in profiled_dirs
                cur = parent[cur]
        if not inherited:
            without_profile.append(dev["name"])

    errors = [{"device": r["device"], "app": r["app_name"], "version": r["app_version"],
               "state": r.get("state")} for r in app_errors]
    errors.sort(key=lambda r: (str(r["device"]).lower(), str(r["app"])))

    return {
        "totals": {"profiles": len(profiles), "devices": len(devices), "device_directories": len(dirs)},
        "profiles_assigned_nowhere": _capped(unassigned, cap),
        "profiles_without_settings": _capped(empty, cap),
        "directories_without_devices": _capped(empty_dirs, cap),
        "devices_without_any_profile": _capped(sorted(without_profile, key=str.lower), cap),
        "devices_outside_any_directory": _capped(sorted(without_dir, key=str.lower), cap),
        "app_installations_with_errors": _capped(errors, cap),
        "notes": [
            "Each list is a place to look, not an error by itself: a profile assigned nowhere can be "
            "a template, a device outside any directory sits at the top level.",
            "A directory counts as without devices when neither it nor a directory below it holds one.",
            "A device counts as without any profile when no profile is assigned to it or to a "
            "directory above it. Objects in the recycle bin are left out.",
        ],
    }
