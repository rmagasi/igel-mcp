"""IMI tool logic: turns IMI v3 answers into compact, model-friendly records.

Kept apart from the MCP layer so it can be tested on recorded answers. Every
function takes a Reader (one per tool call) that counts masked values.
"""

from __future__ import annotations

from typing import Any

from igel_mcp.imi import ImiClient, ImiError

_DROP = frozenset({"links", "objectType"})


class Reader:
    def __init__(self, client: ImiClient) -> None:
        self.client = client
        self.masked = 0
        self._cache: dict[tuple[str, tuple[str, ...]], Any] = {}

    def get(self, path: str, *facets: str) -> Any:
        key = (path, facets)
        if key not in self._cache:
            data, n = self.client.get(path, facets)
            self.masked += n
            self._cache[key] = data
        return self._cache[key]

    def wrap(self, out: dict[str, Any]) -> dict[str, Any]:
        out["source"] = "IMI"
        if self.masked:
            out["masked_values"] = self.masked
        return out


def _clean(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if k not in _DROP}


def _norm_mac(s: str) -> str:
    return s.upper().replace(":", "").replace("-", "").replace(".", "").strip()


def _cap(rows: list[Any], max_rows: int) -> tuple[list[Any], bool]:
    return rows[:max_rows], len(rows) > max_rows


# -- lookups --------------------------------------------------------------------

def firmwares(r: Reader) -> dict[str, dict[str, Any]]:
    data = r.get("firmwares")
    items = data.get("FwResource", []) if isinstance(data, dict) else data
    return {str(f["id"]): f for f in items}


def _fw_text(fws: dict[str, dict[str, Any]], fwid: Any) -> str | None:
    f = fws.get(str(fwid))
    return f.get("version") if f else None


def directories(r: Reader) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    dirs = {str(d["id"]): d for d in r.get("directories/tcdirectories", "children")
            if str(d.get("movedToBin", "false")).lower() != "true"}
    paths: dict[str, str] = {}

    def path(i: str, seen: frozenset[str] = frozenset()) -> str:
        if i in paths:
            return paths[i]
        d = dirs[i]
        parent = str(d.get("parentID"))
        p = (path(parent, seen | {i}) + "/" + d["name"]) if parent in dirs and parent not in seen \
            else d["name"]
        paths[i] = p
        return p

    for i in dirs:
        path(i)
    return dirs, paths


def profiles(r: Reader) -> dict[str, dict[str, Any]]:
    return {str(p["id"]): p for p in r.get("profiles")}


def devices(r: Reader, details: bool = False) -> list[dict[str, Any]]:
    data = r.get("thinclients", "details") if details else r.get("thinclients")
    return [d for d in data if str(d.get("movedToBin", "false")).lower() != "true"]


def device_record(d: dict[str, Any], fws: dict[str, Any], paths: dict[str, str]) -> dict[str, Any]:
    rec = {
        "tcid": int(d["id"]),
        "name": d.get("name"),
        "unit_id": d.get("unitID"),
        "mac": d.get("mac"),
        "last_ip": d.get("lastIP"),
        "os_version": _fw_text(fws, d.get("firmwareID")),
        "directory": paths.get(str(d.get("parentID"))),
    }
    for src, dst in (("lastContact", "last_contact"), ("lastBoottime", "last_boot"),
                     ("deviceType", "device_type"), ("isConnectedViaReverseProxy", "via_reverse_proxy"),
                     ("configChanges", "config_changes")):
        if src in d:
            rec[dst] = d[src]
    return rec


def resolve(r: Reader, identifier: str) -> dict[str, Any]:
    """The device for a tcid, name, unit ID, MAC or IP. Raises on no match,
    returns {"ambiguous": True, ...} on several."""
    key = identifier.strip()
    mac = _norm_mac(key)
    found = [d for d in devices(r) if key == str(d["id"]) or key.lower() == str(d.get("name", "")).lower()
             or (mac and mac in (_norm_mac(str(d.get("mac", ""))), _norm_mac(str(d.get("unitID", "")))))
             or key == d.get("lastIP")]
    if not found:
        raise ImiError(f"no device matches {identifier!r}")
    if len(found) > 1:
        return {"ambiguous": True, "matches": [
            {"tcid": int(d["id"]), "name": d.get("name"), "mac": d.get("mac"), "last_ip": d.get("lastIP")}
            for d in found]}
    return found[0]


# -- tools ----------------------------------------------------------------------

def list_devices(r: Reader, name: str | None, directory: str | None, os_version: str | None,
                 with_details: bool, max_rows: int) -> dict[str, Any]:
    fws, (_, paths) = firmwares(r), directories(r)
    recs = [device_record(d, fws, paths) for d in devices(r, with_details)]
    if name:
        n = name.strip().lower().replace("*", "")
        recs = [x for x in recs if n in str(x["name"]).lower()]
    if directory:
        dl = directory.strip().lower()
        recs = [x for x in recs if x["directory"] and dl in x["directory"].lower()]
    if os_version:
        recs = [x for x in recs if x["os_version"] == os_version.strip()]
    recs.sort(key=lambda x: str(x["name"]).lower())
    rows, truncated = _cap(recs, max_rows)
    return r.wrap({"row_count": len(rows), "truncated": truncated, "rows": rows})


def get_device(r: Reader, identifier: str, check_online: bool) -> dict[str, Any]:
    d = resolve(r, identifier)
    if d.get("ambiguous"):
        return d
    tcid = str(d["id"])
    fws, (_, paths) = firmwares(r), directories(r)
    details = _clean(r.get(f"thinclients/{tcid}", "details"))
    adapters = r.get(f"thinclients/{tcid}", "networkadapters").get("networkAdapters", [])
    attrs = r.get(f"thinclients/{tcid}", "deviceattributes")
    out: dict[str, Any] = {
        "device": device_record(details, fws, paths),
        "details": details,
        "network_adapters": adapters,
        "device_attributes": attrs.get("deviceAttributes", attrs.get("deviceattributes", [])),
        "profiles_by_priority": device_profiles(r, tcid)["profiles_by_priority"],
    }
    if check_online:
        out["online_now"] = device_online(r, tcid)["online"]
    return r.wrap(out)


def device_online(r: Reader, identifier: str) -> dict[str, Any]:
    d = resolve(r, identifier)
    if d.get("ambiguous"):
        return d
    live = r.get(f"thinclients/{d['id']}", "online")
    online = live.get("online")
    if isinstance(online, str):
        online = online.lower() == "true"
    return r.wrap({"tcid": int(d["id"]), "name": d.get("name"), "online": online,
                   "note": "live check: the UMS contacted the device just now"})


def device_profiles(r: Reader, identifier: str) -> dict[str, Any]:
    d = resolve(r, identifier)
    if d.get("ambiguous"):
        return d
    profs, (_, paths) = profiles(r), directories(r)
    rows = []
    for a in sorted(r.get(f"thinclients/{d['id']}/assignments/profiles"),
                    key=lambda a: a.get("assignmentPosition", 0)):
        pid, rec = str(a["assignee"]["id"]), a["receiver"]
        via = "device" if rec.get("type") == "tc" else \
            "directory " + paths.get(str(rec.get("id")), str(rec.get("id")))
        rows.append({"position": a.get("assignmentPosition"), "profileid": int(pid),
                     "profile": profs.get(pid, {}).get("name"), "assigned_via": via})
    return r.wrap({"tcid": int(d["id"]), "name": d.get("name"), "profiles_by_priority": rows,
                   "note": "position 0 wins, as the UMS orders them"})


def directory_tree(r: Reader, include_profiles: bool) -> dict[str, Any]:
    dirs, paths = directories(r)
    profs = profiles(r) if include_profiles else {}
    rows = []
    for i, d in dirs.items():
        children = d.get("DirectoryChildren", [])
        rec = {"dirid": int(i), "path": paths[i], "depth": paths[i].count("/"),
               "devices_direct": sum(1 for c in children if c.get("objectType") == "tc")}
        if include_profiles:
            assigned = r.get(f"directories/tcdirectories/{i}/assignments/profiles")
            rec["profiles"] = [profs.get(str(a["assignee"]["id"]), {}).get("name")
                               for a in sorted(assigned, key=lambda a: a.get("assignmentPosition", 0))]
        rows.append(rec)
    rows.sort(key=lambda x: x["path"].lower())
    return r.wrap({"row_count": len(rows), "rows": rows})


def _find_directory(dirs: dict[str, Any], paths: dict[str, str], directory: str) -> str:
    key = directory.strip().strip("/")
    hits = [i for i in dirs if key == i or key.lower() == paths[i].lower()]
    if not hits:
        hits = [i for i in dirs if key.lower() == dirs[i]["name"].lower()]
    if not hits:
        raise ImiError(f"no device directory matches {directory!r}")
    if len(hits) > 1:
        raise ImiError(f"{directory!r} matches several directories: " +
                       ", ".join(paths[i] for i in hits) + ". Use the full path or the dirid")
    return hits[0]


def devices_in_directory(r: Reader, directory: str, recursive: bool, max_rows: int) -> dict[str, Any]:
    dirs, paths = directories(r)
    root = _find_directory(dirs, paths, directory)
    todo, ids, tcids = [root], set(), set()
    while todo:
        i = todo.pop()
        if i in ids:
            continue
        ids.add(i)
        for c in dirs[i].get("DirectoryChildren", []):
            if c.get("objectType") == "tc":
                tcids.add(str(c["id"]))
            elif c.get("objectType") == "tcdirectory" and recursive and str(c["id"]) in dirs:
                todo.append(str(c["id"]))
    fws = firmwares(r)
    recs = sorted((device_record(d, fws, paths) for d in devices(r) if str(d["id"]) in tcids),
                  key=lambda x: str(x["name"]).lower())
    rows, truncated = _cap(recs, max_rows)
    return r.wrap({"directory": paths[root], "row_count": len(rows), "truncated": truncated,
                   "rows": rows})


def list_profiles(r: Reader) -> dict[str, Any]:
    fws = firmwares(r)
    rows = [{"profileid": int(p["id"]), "name": p.get("name"),
             "firmware": _fw_text(fws, p.get("firmwareID")) if str(p.get("firmwareID")) != "0" else None,
             "master_profile": p.get("isMasterProfile"), "overrides_sessions": p.get("overridesSessions")}
            for p in profiles(r).values() if str(p.get("movedToBin", "false")).lower() != "true"]
    rows.sort(key=lambda x: str(x["name"]).lower())
    return r.wrap({"row_count": len(rows), "rows": rows})


def profile_assignments(r: Reader, profile: str) -> dict[str, Any]:
    profs = profiles(r)
    key = profile.strip()
    hits = [p for p in profs.values() if key == str(p["id"]) or key.lower() == str(p.get("name", "")).lower()]
    if not hits:
        raise ImiError(f"no profile matches {profile!r}")
    if len(hits) > 1:
        return {"ambiguous": True, "matches": [{"profileid": int(p["id"]), "name": p["name"]} for p in hits]}
    pid = str(hits[0]["id"])
    _, paths = directories(r)
    names = {str(d["id"]): d.get("name") for d in devices(r)}
    tcs = [{"tcid": int(a["receiver"]["id"]), "name": names.get(str(a["receiver"]["id"]))}
           for a in r.get(f"profiles/{pid}/assignments/thinclients")]
    dirs = [{"dirid": int(a["receiver"]["id"]), "path": paths.get(str(a["receiver"]["id"]))}
            for a in r.get(f"profiles/{pid}/assignments/tcdirectories")]
    return r.wrap({"profileid": int(pid), "profile": hits[0]["name"], "devices_direct": tcs,
                   "directories": dirs})


def list_firmwares(r: Reader) -> dict[str, Any]:
    counts: dict[str, int] = {}
    for d in devices(r):
        counts[str(d.get("firmwareID"))] = counts.get(str(d.get("firmwareID")), 0) + 1
    rows = [{"firmwareid": int(i), "product": f.get("product"), "version": f.get("version"),
             "type": f.get("firmwareType"), "devices": counts.get(i, 0)} for i, f in firmwares(r).items()]
    rows.sort(key=lambda x: (str(x["product"]), str(x["version"])))
    return r.wrap({"row_count": len(rows), "rows": rows})


def login_history(r: Reader, device_name: str | None, max_rows: int) -> dict[str, Any]:
    rows = []
    for d in r.get("thinclients", "loginhistory"):
        if device_name and device_name.strip().lower() != str(d.get("name", "")).lower():
            continue
        for k, v in d.items():
            if "login" in k.lower() and isinstance(v, list):
                for entry in v:
                    rows.append({"device": d.get("name"), **(_clean(entry) if isinstance(entry, dict)
                                                             else {"entry": entry})})
    rows, truncated = _cap(rows, max_rows)
    return r.wrap({"row_count": len(rows), "truncated": truncated, "rows": rows})


def assets(r: Reader, history: bool, search: str | None, max_rows: int) -> dict[str, Any]:
    data = r.get("assethistory" if history else "assetinfo")
    key = "assethistories" if history else "assetinfos"
    items = [_clean(x) if isinstance(x, dict) else x for x in (data.get(key, []) if isinstance(data, dict) else data)]
    if search:
        s = search.strip().lower()
        items = [x for x in items if s in str(x).lower()]
    rows, truncated = _cap(items, max_rows)
    return r.wrap({"row_count": len(rows), "truncated": truncated, "rows": rows,
                   "note": "asset data needs the asset inventory feature of the UMS license"})
