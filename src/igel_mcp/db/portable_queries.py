"""Built-in queries in portable SQL, for Apache Derby and Microsoft SQL Server.

Same names and output columns as postgres_queries.py, so the tools work
unchanged. Derby has no WITH RECURSIVE, no string_agg and no ILIKE: the
directory tree, inherited profiles and lists are computed in Python from
small, plain queries that SQL Server runs as they are. Parameters use :name.
A backend can replace single queries through its query_overrides mapping
(SQL Server: no SYSIBM.SYSDUMMY1).
"""

from __future__ import annotations

import datetime as dt
from typing import Any

from igel_mcp.db.base import QueryResult

# -- plain SQL ----------------------------------------------------------------

_SQL: dict[str, str] = {
    "list_devices": """
        SELECT tc.tcid, tc.tcname AS "name", tc.unit_id, tc.lastknownip AS last_ip,
               f.version AS os_version, hw.devicetype AS device_type,
               cs.current_state AS connection_state, cs.state_update_time AS state_checked_utc,
               d.name AS "directory", tc.site, tc.department
        FROM thinclient tc
        JOIN firmware f ON f.firmwareid = tc.firmwareid
        LEFT JOIN hardware_information hw ON hw.mac = tc.macaddress
        LEFT JOIN tc_connection_state cs ON cs.unit_id = tc.unit_id AND cs."TYPE" = 'IGEL'
        LEFT JOIN thinclientisindirectory td ON td.tcid = tc.tcid
        LEFT JOIN directories d ON d.dirid = td.dirid
        WHERE tc.movedtobin IS NULL
          AND (CAST(:name AS VARCHAR(200)) IS NULL OR LOWER(tc.tcname) LIKE LOWER(CAST(:name AS VARCHAR(200))))
          AND (CAST(:state AS VARCHAR(20)) IS NULL OR cs.current_state = CAST(:state AS VARCHAR(20)))
          AND (CAST(:os_version AS VARCHAR(80)) IS NULL OR f.version = CAST(:os_version AS VARCHAR(80)))
        ORDER BY tc.tcname
    """,
    "device_core": """
        SELECT tc.tcid, tc.tcname AS "name", tc.unit_id, tc.macaddress AS mac,
               tc.lastknownip AS last_ip, tc.network_name, tc.ostype AS os_type,
               f.version AS os_version, f.modelname AS firmware_model, tc.protocol,
               tc.licence_model_name AS license_model, tc.site, tc.department, tc.costcenter,
               tc.tccomment AS "comment", tc.assetid, tc.serialnumber, tc.productid,
               tc.lastboottime AS last_boot_utc, tc.total_uptime, tc.total_usagetime,
               cs.current_state AS connection_state, cs.state_update_time AS state_checked_utc,
               cs.reverse_proxy_connection_info AS reverse_proxy,
               hw.devicetype AS device_type, hw.cpu_type, hw.cpu_speed, hw.memorysize AS memory_mb,
               hw.flashsize AS flash_mb, hw.graphicschipset0 AS graphics,
               hw.monitor1_vendor, hw.monitor1_model, hw.monitor1_native_resolution,
               hw.monitor2_vendor, hw.monitor2_model, hw.monitor2_native_resolution,
               hw.bios_vendor, hw.bios_version, hw.bootmode, hw.battery_level
        FROM thinclient tc
        JOIN firmware f ON f.firmwareid = tc.firmwareid
        LEFT JOIN hardware_information hw ON hw.mac = tc.macaddress
        LEFT JOIN tc_connection_state cs ON cs.unit_id = tc.unit_id AND cs."TYPE" = 'IGEL'
        WHERE tc.tcid = :tcid
    """,
    "device_apps": """
        SELECT v.app_name, v.app_version, i.state, i.is_error, i.state_message,
               i.state_date AS state_date_utc
        FROM thinclient_app_installation i
        JOIN app_version v ON v.app_version_id = i.app_version_id
        WHERE i.tcid = :tcid
        ORDER BY v.app_name
    """,
    "device_licenses": """
        SELECT service_id, license_state, license_category, expiration_date, is_unlimited
        FROM tc_license_status_info WHERE tcid = :tcid ORDER BY license_state, service_id
    """,
    "device_network_adapters": """
        SELECT "TYPE" AS "type", mac, "NAME" AS "name", state FROM networkadapter_information
        WHERE tcid = :tcid ORDER BY 1, 3
    """,
    "device_attributes": """
        SELECT a.attributename AS "attribute", a.attrtype AS "type", v.attributevalue AS "value"
        FROM thinclientattributevalues v JOIN thinclientattributes a ON a.attrid = v.attrid
        WHERE v.tcid = :tcid ORDER BY a.attrorderid
    """,
    "device_settings": """
        SELECT classname, instancenr, pvalue FROM thinclientsettings
        WHERE tcid = :tcid ORDER BY classname, instancenr
    """,
    "profile_settings": """
        SELECT CAST('profile' AS VARCHAR(10)) AS "level", CAST(NULL AS INTEGER) AS "instance",
               classname, pvalue
        FROM profilesettings WHERE profileid = :profileid
        UNION ALL
        SELECT CAST('instance' AS VARCHAR(10)) AS "level", instanceid AS "instance", classname, pvalue
        FROM profileinstancesettings WHERE profileid = :profileid
        ORDER BY 1 DESC, 2, 3
    """,
    "list_views": """
        SELECT a."NAME" AS "name", a.description, a.shared, a.username AS "owner",
               q.wql_string AS "filter"
        FROM advanced_search a
        LEFT JOIN advanced_search_query q ON q.advanced_search_query_id = a.query_id
        WHERE a.movedtobin IS NULL AND a."TYPE" = 'view'
        ORDER BY 1
    """,
    "os_versions": """
        SELECT f.version AS os_version, f.modelname AS firmware_model, COUNT(*) AS devices,
               SUM(CASE WHEN cs.current_state = 'CONNECTED' THEN 1 ELSE 0 END) AS connected
        FROM thinclient tc
        JOIN firmware f ON f.firmwareid = tc.firmwareid
        LEFT JOIN tc_connection_state cs ON cs.unit_id = tc.unit_id AND cs."TYPE" = 'IGEL'
        WHERE tc.movedtobin IS NULL
        GROUP BY f.version, f.modelname ORDER BY 3 DESC
    """,
    "app_overview": """
        SELECT v.app_name, v.app_version, i.state, i.is_error, COUNT(*) AS devices
        FROM thinclient_app_installation i
        JOIN app_version v ON v.app_version_id = i.app_version_id
        JOIN thinclient tc ON tc.tcid = i.tcid AND tc.movedtobin IS NULL
        GROUP BY v.app_name, v.app_version, i.state, i.is_error
        ORDER BY v.app_name, v.app_version
    """,
    "license_overview": """
        SELECT l.service_id, l.license_state, l.license_category, COUNT(*) AS devices,
               MIN(l.expiration_date) AS first_expiry, MAX(l.expiration_date) AS last_expiry
        FROM tc_license_status_info l
        JOIN thinclient tc ON tc.tcid = l.tcid AND tc.movedtobin IS NULL
        GROUP BY l.service_id, l.license_state, l.license_category
        ORDER BY l.license_state, l.service_id
    """,
    "effective_profile_settings": """
        SELECT profileid, classname, instancenr, pvalue, variablesubstitutionactive,
               variableexpression
        FROM profilesettings WHERE profileid IN (:ids)
    """,
    "effective_profile_instances": """
        SELECT pi.profileid, pi.instanceid, pi.classname AS instance_class, s.classname, s.pvalue
        FROM profileinstances pi
        JOIN profileinstancesettings s ON s.profileid = pi.profileid AND s.instanceid = pi.instanceid
        WHERE pi.profileid IN (:ids)
        ORDER BY pi.profileid, pi.instanceid, s.classname
    """,
    "effective_device_instances": """
        SELECT i.instanceid, i.classname AS instance_class, s.classname, s.pvalue
        FROM thinclientinstances i
        JOIN thinclientinstancesettings s ON s.tcid = i.tcid AND s.instanceid = i.instanceid
        WHERE i.tcid = :tcid
        ORDER BY i.instanceid, s.classname
    """,
    "effective_device_profile_instance_values": """
        SELECT classname, instanceid, pvalue FROM tcsettingsforprofileinstances
        WHERE tcid = :tcid ORDER BY instanceid, classname
    """,
    "effective_defaults": """
        SELECT 1 AS pref, classname, instancenr, defaultvalue FROM app_defaultvalues
        WHERE app_version_id IN (SELECT app_version_id FROM thinclient_app_installation
                                 WHERE tcid = :tcid)
          AND classname IN (:classes)
        UNION ALL
        SELECT 2 AS pref, classname, instancenr, defaultvalue FROM defaultvalues
        WHERE firmwareid = (SELECT firmwareid FROM thinclient WHERE tcid = :tcid)
          AND classname IN (:classes)
        ORDER BY 1
    """,
    # fleet-wide rows for the device settings report (fleet_settings.py)
    "fleet_device_count": "SELECT COUNT(*) AS n FROM thinclient WHERE movedtobin IS NULL",
    "fleet_device_settings": """
        SELECT s.tcid, tc.tcname AS "name", s.classname, s.instancenr, s.pvalue
        FROM thinclientsettings s
        JOIN thinclient tc ON tc.tcid = s.tcid AND tc.movedtobin IS NULL
        ORDER BY s.tcid, s.classname, s.instancenr
    """,
    "fleet_device_dirs": """
        SELECT td.tcid, td.dirid FROM thinclientisindirectory td
        JOIN thinclient tc ON tc.tcid = td.tcid AND tc.movedtobin IS NULL
    """,
    "fleet_direct_profiles": """
        SELECT tp.tcid, p.profileid, p."NAME" AS "name", p.is_master_profile
        FROM thinclienthasprofile tp
        JOIN profiles p ON p.profileid = tp.profileid AND p.movedtobin IS NULL
    """,
    "fleet_dirs": """
        SELECT dirid, "NAME" AS "name", memberof FROM directories
        WHERE movedtobin IS NULL AND "TYPE" = 'tc'
    """,
    "fleet_dir_profiles": """
        SELECT dp.dirid, p.profileid, p."NAME" AS "name", p.is_master_profile
        FROM directoryhasprofile dp
        JOIN profiles p ON p.profileid = dp.profileid AND p.movedtobin IS NULL
    """,
    "fleet_profile_settings": """
        SELECT profileid, classname, instancenr, pvalue FROM profilesettings
        WHERE classname IN (:classes)
    """,
    "fleet_device_instances": """
        SELECT i.tcid, i.classname AS instance_class, COUNT(*) AS n
        FROM thinclientinstances i
        JOIN thinclient tc ON tc.tcid = i.tcid AND tc.movedtobin IS NULL
        GROUP BY i.tcid, i.classname
    """,
    "fleet_machine_specific": "SELECT DISTINCT classname FROM machinespecific",
    "fleet_page_versions": """
        SELECT DISTINCT c.app_version_id FROM app_confdlg_info c
        WHERE c.app_version_id IN (SELECT app_version_id FROM thinclient_app_installation)
    """,
    # read with known_raw: pagedesc is a binary column holding JSON text
    "fleet_pages": """
        SELECT app_version_id, pagedesc, translations FROM app_confdlg_info
        WHERE app_version_id IN (:ids)
    """,
    # setting finder: where a setting is set (find_setting in server.py)
    "find_profile_settings": """
        SELECT p.profileid, p."NAME" AS profile_name, s.classname, s.instancenr, s.pvalue
        FROM profilesettings s
        JOIN profiles p ON p.profileid = s.profileid AND p.movedtobin IS NULL
        WHERE LOWER(s.classname) LIKE LOWER(CAST(:pat AS VARCHAR(250)))
        ORDER BY s.classname, p.profileid
    """,
    "find_profile_instance_settings": """
        SELECT p.profileid, p."NAME" AS profile_name, s.classname, s.instanceid AS instancenr, s.pvalue
        FROM profileinstancesettings s
        JOIN profiles p ON p.profileid = s.profileid AND p.movedtobin IS NULL
        WHERE LOWER(s.classname) LIKE LOWER(CAST(:pat AS VARCHAR(250)))
        ORDER BY s.classname, p.profileid
    """,
    "find_device_settings": """
        SELECT tc.tcname AS device_name, s.classname, s.instancenr, s.pvalue
        FROM thinclientsettings s
        JOIN thinclient tc ON tc.tcid = s.tcid AND tc.movedtobin IS NULL
        WHERE LOWER(s.classname) LIKE LOWER(CAST(:pat AS VARCHAR(250)))
        ORDER BY s.classname, tc.tcname
    """,
    "find_device_instance_settings": """
        SELECT tc.tcname AS device_name, s.classname, s.instanceid AS instancenr, s.pvalue
        FROM thinclientinstancesettings s
        JOIN thinclient tc ON tc.tcid = s.tcid AND tc.movedtobin IS NULL
        WHERE LOWER(s.classname) LIKE LOWER(CAST(:pat AS VARCHAR(250)))
        ORDER BY s.classname, tc.tcname
    """,
    # hygiene report (hygiene.py)
    "fleet_profiles": """SELECT profileid, "NAME" AS "name" FROM profiles WHERE movedtobin IS NULL""",
    "fleet_devices": """SELECT tcid, tcname AS "name" FROM thinclient WHERE movedtobin IS NULL""",
    # version spread (fleet_overview.py)
    "fleet_device_os": """
        SELECT tc.tcid, tc.tcname AS "name", f.version AS os_version
        FROM thinclient tc LEFT JOIN firmware f ON f.firmwareid = tc.firmwareid
        WHERE tc.movedtobin IS NULL
    """,
    "fleet_device_apps": """
        SELECT i.tcid, v.app_name, v.app_version
        FROM thinclient_app_installation i
        JOIN app_version v ON v.app_version_id = i.app_version_id
        JOIN thinclient tc ON tc.tcid = i.tcid AND tc.movedtobin IS NULL
    """,
    "fleet_profile_setting_counts": "SELECT profileid, COUNT(*) AS n FROM profilesettings GROUP BY profileid",
    "fleet_profile_instance_counts": "SELECT profileid, COUNT(*) AS n FROM profileinstances GROUP BY profileid",
    "fleet_app_errors": """
        SELECT tc.tcname AS device, v.app_name, v.app_version, i.state
        FROM thinclient_app_installation i
        JOIN thinclient tc ON tc.tcid = i.tcid AND tc.movedtobin IS NULL
        JOIN app_version v ON v.app_version_id = i.app_version_id
        WHERE i.is_error = 1
    """,
}


def sql_for(b: Any, name: str) -> str:
    """The SQL text of a query, after the backend's overrides."""
    overrides = getattr(b, "query_overrides", None) or {}
    if name in overrides:
        return overrides[name]
    return _SQL_INTERNAL[name] if name in _SQL_INTERNAL else _SQL[name]


def _rows(b: Any, name: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """All rows of an internal helper query, never cut by the user row cap."""
    return b.run(sql_for(b, name), params or {}, max_rows=b.CATALOG_ROWS).as_records()


def _result(columns: list[str], records: list[dict[str, Any]], max_rows: int | None,
            b: Any) -> QueryResult:
    cap = max_rows if max_rows == b.CATALOG_ROWS else b.cap(max_rows)
    rows = [[r.get(c) for c in columns] for r in records]
    return QueryResult(columns, rows[:cap], truncated=len(rows) > cap)


# small helper queries for the Python-side logic
_SQL_INTERNAL: dict[str, str] = {
    "directories": """SELECT dirid, "NAME" AS "name", memberof FROM directories
                      WHERE movedtobin IS NULL AND "TYPE" = 'tc'""",
    "device_dirs": "SELECT dirid FROM thinclientisindirectory WHERE tcid = :tcid",
    "dir_profiles": """SELECT dp.dirid, p.profileid, p."NAME" AS "name", p.is_master_profile
                       FROM directoryhasprofile dp
                       JOIN profiles p ON p.profileid = dp.profileid AND p.movedtobin IS NULL""",
    "device_direct_profiles": """SELECT p.profileid, p."NAME" AS "name", p.is_master_profile
                                 FROM thinclienthasprofile tp
                                 JOIN profiles p ON p.profileid = tp.profileid AND p.movedtobin IS NULL
                                 WHERE tp.tcid = :tcid""",
    "dir_device_counts": """SELECT td.dirid, COUNT(*) AS n FROM thinclientisindirectory td
                            JOIN thinclient tc ON tc.tcid = td.tcid AND tc.movedtobin IS NULL
                            GROUP BY td.dirid""",
    "devices_in_dirs": """SELECT tc.tcid, tc.tcname AS "name", tc.unit_id, d."NAME" AS "directory",
                                 cs.current_state AS connection_state, f.version AS os_version
                          FROM thinclient tc
                          JOIN thinclientisindirectory td ON td.tcid = tc.tcid
                          JOIN directories d ON d.dirid = td.dirid
                          JOIN firmware f ON f.firmwareid = tc.firmwareid
                          LEFT JOIN tc_connection_state cs ON cs.unit_id = tc.unit_id AND cs."TYPE" = 'IGEL'
                          WHERE tc.movedtobin IS NULL AND td.dirid IN (:dirids)
                          ORDER BY tc.tcname""",
    "profiles": """SELECT p.profileid, p."NAME" AS "name", p.description, al.app_line_name AS based_on_app
                   FROM profiles p
                   LEFT JOIN profile_based_on_app pa ON pa.profileid = p.profileid
                   LEFT JOIN app_line al ON al.app_line_id = pa.app_line_id
                   WHERE p.movedtobin IS NULL ORDER BY 2""",
    "profile_dir_names": """SELECT dp.profileid, d."NAME" AS "name" FROM directoryhasprofile dp
                            JOIN directories d ON d.dirid = dp.dirid""",
    "profile_device_counts": """SELECT profileid, COUNT(*) AS n FROM thinclienthasprofile
                                GROUP BY profileid""",
    "summary_counts": """SELECT (SELECT MAX(majorversion) FROM schemaversion) AS major,
                                (SELECT MAX(minorversion) FROM schemaversion) AS minor,
                                (SELECT COUNT(*) FROM thinclient WHERE movedtobin IS NULL) AS devices,
                                (SELECT COUNT(*) FROM tc_connection_state cs
                                   JOIN thinclient tc ON tc.unit_id = cs.unit_id AND tc.movedtobin IS NULL
                                  WHERE cs.current_state = 'CONNECTED') AS devices_connected,
                                (SELECT COUNT(*) FROM directories WHERE movedtobin IS NULL AND "TYPE" = 'tc')
                                   AS device_directories,
                                (SELECT COUNT(*) FROM profiles WHERE movedtobin IS NULL) AS profiles,
                                (SELECT COUNT(*) FROM advanced_search WHERE movedtobin IS NULL AND "TYPE" = 'view')
                                   AS views,
                                (SELECT COUNT(*) FROM trustees) AS ums_admin_accounts
                         FROM SYSIBM.SYSDUMMY1""",
    "servers": "SELECT hostname FROM rmhost ORDER BY 1",
    "find_device": """SELECT tcid FROM thinclient WHERE movedtobin IS NULL
                      AND (tcid = :tcid OR LOWER(tcname) = LOWER(:key) OR UPPER(unit_id) = :mac
                           OR lastknownip = :key)
                      ORDER BY tcid""",
    "licenses_expiring": """SELECT tc.tcname AS device, l.service_id, l.license_category, l.expiration_date
                            FROM tc_license_status_info l
                            JOIN thinclient tc ON tc.tcid = l.tcid AND tc.movedtobin IS NULL
                            WHERE l.license_state = 'LICENSED' AND COALESCE(l.is_unlimited, 0) = 0
                              AND l.expiration_date <= :cutoff
                            ORDER BY l.expiration_date, tc.tcname""",
    "login_history": """SELECT tc.tcname AS device, l.username, l.logintime AS login_utc,
                               l.logofftime AS logoff_utc, l.logontype AS login_type, l.loginresult AS result
                        FROM tclogin l JOIN thinclient tc ON tc.tcid = l.tcid
                        WHERE (CAST(:device AS VARCHAR(100)) IS NULL OR LOWER(tc.tcname) = LOWER(CAST(:device AS VARCHAR(100))))
                          AND (CAST(:user AS VARCHAR(100)) IS NULL OR LOWER(l.username) LIKE LOWER(CAST(:user AS VARCHAR(100))))
                          AND l.logintime >= :since
                        ORDER BY l.logintime DESC""",
}


# -- Python-side queries --------------------------------------------------------

def _dir_maps(b: Any) -> tuple[dict[int, dict[str, Any]], dict[int, str]]:
    dirs = {d["dirid"]: d for d in _rows(b, "directories")}
    paths: dict[int, str] = {}

    def path(dirid: int, seen: frozenset = frozenset()) -> str:
        if dirid in paths:
            return paths[dirid]
        d = dirs[dirid]
        parent = d["memberof"]
        if parent in dirs and parent not in seen:
            p = path(parent, seen | {dirid}) + "/" + d["name"]
        else:
            p = d["name"]
        paths[dirid] = p
        return p

    for dirid in dirs:
        path(dirid)
    return dirs, paths


def _chain(dirs: dict[int, dict[str, Any]], start: int) -> list[int]:
    out, cur, seen = [], start, set()
    while cur in dirs and cur not in seen:
        seen.add(cur)
        out.append(cur)
        cur = dirs[cur]["memberof"]
    return out


def ums_summary(b: Any, p: dict[str, Any], max_rows: int | None) -> QueryResult:
    c = _rows(b, "summary_counts")[0]
    servers = ", ".join(r["hostname"] for r in _rows(b, "servers"))
    rec = {"schema_version": f"{int(c['major'])}.{int(c['minor']):02d}", "ums_servers": servers,
           **{k: c[k] for k in ("devices", "devices_connected", "device_directories", "profiles",
                                "views", "ums_admin_accounts")}}
    return _result(list(rec), [rec], max_rows, b)


def find_device(b: Any, p: dict[str, Any], max_rows: int | None) -> QueryResult:
    key = str(p.get("key", "")).strip()
    params = {"tcid": int(key) if key.isdigit() else -1, "key": key,
              "mac": key.upper().replace(":", "").replace("-", "")}
    return _result(["tcid"], _rows(b, "find_device", params), max_rows, b)


def device_directory_path(b: Any, p: dict[str, Any], max_rows: int | None) -> QueryResult:
    dirs, paths = _dir_maps(b)
    own = [r["dirid"] for r in _rows(b, "device_dirs", {"tcid": p["tcid"]})]
    path = paths.get(own[0]) if own else None
    return _result(["directory_path"], [{"directory_path": path}], max_rows, b)


def effective_assignments(b: Any, p: dict[str, Any], max_rows: int | None) -> QueryResult:
    dirs, _ = _dir_maps(b)
    by_dir: dict[int, list[dict[str, Any]]] = {}
    for r in _rows(b, "dir_profiles"):
        by_dir.setdefault(r["dirid"], []).append(r)
    out = [{"profileid": r["profileid"], "name": r["name"], "is_master_profile": r["is_master_profile"],
            "distance": 0, "via": "device"} for r in _rows(b, "device_direct_profiles", {"tcid": p["tcid"]})]
    for own in (r["dirid"] for r in _rows(b, "device_dirs", {"tcid": p["tcid"]})):
        for distance, dirid in enumerate(_chain(dirs, own), 1):
            for r in by_dir.get(dirid, []):
                out.append({"profileid": r["profileid"], "name": r["name"],
                            "is_master_profile": r["is_master_profile"], "distance": distance,
                            "via": "directory " + dirs[dirid]["name"]})
    return _result(["profileid", "name", "is_master_profile", "distance", "via"], out, max_rows, b)


def device_profiles(b: Any, p: dict[str, Any], max_rows: int | None) -> QueryResult:
    rows = effective_assignments(b, p, b.CATALOG_ROWS).as_records()
    recs = sorted(({"profileid": r["profileid"], "profile": r["name"],
                    "assigned_via": r["via"] if r["via"] != "device" else "direct"} for r in rows),
                  key=lambda r: r["profile"])
    return _result(["profileid", "profile", "assigned_via"], recs, max_rows, b)


def directory_tree(b: Any, p: dict[str, Any], max_rows: int | None) -> QueryResult:
    dirs, paths = _dir_maps(b)
    counts = {r["dirid"]: r["n"] for r in _rows(b, "dir_device_counts")}
    profs: dict[int, list[str]] = {}
    for r in _rows(b, "dir_profiles"):
        profs.setdefault(r["dirid"], []).append(r["name"])
    recs = [{"dirid": d, "path": paths[d], "depth": paths[d].count("/"),
             "devices_direct": counts.get(d, 0),
             "profiles": ", ".join(sorted(profs[d])) if d in profs else None} for d in dirs]
    recs.sort(key=lambda r: r["path"])
    return _result(["dirid", "path", "depth", "devices_direct", "profiles"], recs, max_rows, b)


def devices_in_directory(b: Any, p: dict[str, Any], max_rows: int | None) -> QueryResult:
    dirs, _ = _dir_maps(b)
    root = p["dirid"]
    ids = {root} if root in dirs else set()
    if p.get("recursive", True):
        changed = True
        while changed:
            changed = False
            for d, info in dirs.items():
                if info["memberof"] in ids and d not in ids:
                    ids.add(d)
                    changed = True
    res = b.run(sql_for(b, "devices_in_dirs"), {"dirids": sorted(ids)}, max_rows=max_rows)
    return res


def list_profiles(b: Any, p: dict[str, Any], max_rows: int | None) -> QueryResult:
    dirnames: dict[int, list[str]] = {}
    for r in _rows(b, "profile_dir_names"):
        dirnames.setdefault(r["profileid"], []).append(r["name"])
    counts = {r["profileid"]: r["n"] for r in _rows(b, "profile_device_counts")}
    recs = [{**r, "assigned_directories": ", ".join(sorted(dirnames[r["profileid"]]))
             if r["profileid"] in dirnames else None,
             "assigned_devices_direct": counts.get(r["profileid"], 0)} for r in _rows(b, "profiles")]
    cols = ["profileid", "name", "description", "based_on_app", "assigned_directories",
            "assigned_devices_direct"]
    return _result(cols, recs, max_rows, b)


def licenses_expiring(b: Any, p: dict[str, Any], max_rows: int | None) -> QueryResult:
    cutoff = dt.datetime.now() + dt.timedelta(days=int(p.get("days", 30)))
    return b.run(sql_for(b, "licenses_expiring"), {"cutoff": cutoff}, max_rows=max_rows)


def login_history(b: Any, p: dict[str, Any], max_rows: int | None) -> QueryResult:
    since = dt.datetime.now() - dt.timedelta(days=int(p.get("days", 30)))
    user = p.get("user")
    return b.run(sql_for(b, "login_history"),
                 {"device": p.get("device"), "user": user, "since": since}, max_rows=max_rows)


QUERIES: dict[str, Any] = {
    **_SQL,
    "ums_summary": ums_summary,
    "find_device": find_device,
    "device_directory_path": device_directory_path,
    "device_profiles": device_profiles,
    "effective_assignments": effective_assignments,
    "directory_tree": directory_tree,
    "devices_in_directory": devices_in_directory,
    "list_profiles": list_profiles,
    "licenses_expiring": licenses_expiring,
    "login_history": login_history,
}
