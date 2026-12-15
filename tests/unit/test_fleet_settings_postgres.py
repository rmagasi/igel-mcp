"""The device settings report on a real PostgreSQL, with a small stand-in schema.

Runs only where the optional package pgserver is installed (an embedded
PostgreSQL for tests), it is skipped everywhere else. The schema holds just the
tables and columns the fleet_ queries read, with the PostgreSQL types of the
UMS schema (boolean, bytea). It checks the SQL and the reading of the page
descriptions, not the UMS itself.
"""

import json
import os
import time

import pytest

pgserver = pytest.importorskip("pgserver")
psycopg = pytest.importorskip("psycopg")

import igel_mcp.server as s  # noqa: E402
from igel_mcp.config import DbConfig  # noqa: E402
from igel_mcp.db.postgres import PostgresBackend  # noqa: E402
from igel_mcp.fleet_settings import DEVICE_SPECIFIC, DEVICE_WRITTEN, NOT_ON_A_PAGE  # noqa: E402

SCHEMA = """
CREATE SCHEMA rmlogin;
SET search_path = rmlogin;
CREATE TABLE thinclient (tcid int PRIMARY KEY, tcname varchar(200), movedtobin timestamp);
CREATE TABLE thinclientsettings (classname varchar(200), instancenr int, pvalue varchar(4000), tcid int);
CREATE TABLE directories (dirid int PRIMARY KEY, name varchar(200), memberof int, type varchar(20),
                          movedtobin timestamp);
CREATE TABLE thinclientisindirectory (tcid int, dirid int);
CREATE TABLE profiles (profileid int PRIMARY KEY, name varchar(200), is_master_profile boolean,
                       movedtobin timestamp);
CREATE TABLE thinclienthasprofile (tcid int, profileid int);
CREATE TABLE directoryhasprofile (dirid int, profileid int);
CREATE TABLE profilesettings (profileid int, classname varchar(200), instancenr int, pvalue varchar(4000),
                              variablesubstitutionactive boolean, variableexpression varchar(400));
CREATE TABLE thinclientinstances (tcid int, instanceid int, classname varchar(200));
CREATE TABLE machinespecific (classname varchar(200), instancenr int);
CREATE TABLE app_confdlg_info (confdlg_info_id int PRIMARY KEY, pagedesc bytea, translations bytea,
                               app_version_id int);
CREATE TABLE thinclient_app_installation (tcid int, app_version_id int);
"""

PAGE_BASE = json.dumps({"ui.keyboard": {"elements": {
    "0": {"type": "generic", "paramId": "userinterface.keyboard.layout"},
    "1": {"type": "generic", "paramId": "network.dns.hostname"},
    "2": {"type": "generic", "paramId": "windowmanager.wm%.variables.taskbarposition"}}}}, indent=2)
PAGE_OLD = json.dumps({"old": {"elements": {"0": {"paramId": "only.in.an.old.version"}}}})

# IGEL_MCP_TEST_FLEET=20000 gives a feel for a large fleet (about 1 s per call here)
FLEET = int(os.environ.get("IGEL_MCP_TEST_FLEET", "400"))


@pytest.fixture(scope="module")
def backend(tmp_path_factory):
    server = pgserver.get_server(tmp_path_factory.mktemp("pg"))
    uri = server.get_uri()
    with psycopg.connect(uri, autocommit=True) as conn:
        conn.execute(SCHEMA)
        cur = conn.cursor()
        cur.execute("SET search_path = rmlogin")
        cur.execute("INSERT INTO directories VALUES (1,'Lab',NULL,'tc',NULL),(2,'Office',1,'tc',NULL),"
                    "(3,'Test',1,'tc',NULL),(4,'Fleet',NULL,'tc',NULL),(5,'Gone',NULL,'tc',now())")
        cur.execute("INSERT INTO profiles VALUES (100,'Base',false,NULL),(101,'Tie',false,NULL),"
                    "(102,'Deleted',false,now())")
        cur.execute("INSERT INTO directoryhasprofile VALUES (1,100),(3,101),(3,102),(4,100)")
        cur.execute("INSERT INTO profilesettings VALUES "
                    "(101,'userinterface.keyboard.layout',-1,'<de_DE>',false,NULL),"
                    "(102,'windowmanager.wm%.variables.taskbarposition',0,'<Bottom>',false,NULL),"
                    "(100,'userinterface.screen.timeout',-1,'<5>',false,NULL)")
        cur.execute("INSERT INTO machinespecific VALUES ('network.dns.hostname',-1),"
                    "('x.drivers.currentdriver',-1)")
        cur.execute("INSERT INTO app_confdlg_info VALUES (1,%s,NULL,10),(2,%s,NULL,11),(3,NULL,NULL,12)",
                    (PAGE_BASE.encode(), PAGE_OLD.encode()))
        devices = [(1, "tc01", 2), (2, "tc02", 3), (3, "tc03", 1)]
        devices += [(1000 + i, f"fl-{i:05d}", 4) for i in range(FLEET)]
        cur.executemany("INSERT INTO thinclient VALUES (%s,%s,NULL)", [(t, n) for t, n, _ in devices])
        cur.execute("INSERT INTO thinclient VALUES (9,'binned',now())")
        cur.executemany("INSERT INTO thinclientisindirectory VALUES (%s,%s)", [(t, d) for t, _, d in devices])
        cur.executemany("INSERT INTO thinclient_app_installation VALUES (%s,10)", [(t,) for t, _, _ in devices])
        rows = []
        for t, name, _ in devices:
            rows.append(("x.drivers.currentdriver", -1, "<vmware>", t))
            rows.append(("system.default_apps.browser", -1, "<edge>", t))
            if t < 1000 or t % 10 == 0:
                rows.append(("userinterface.keyboard.layout", -1, "<de_CH>", t))
            if t % 25 == 0:
                rows.append(("network.dns.hostname", -1, f"<{name}>", t))
        rows.append(("windowmanager.wm%.variables.taskbarposition", 0, "<Top>", 2))
        rows.append(("userinterface.keyboard.layout", -1, "<fr_CH>", 9))
        cur.executemany("INSERT INTO thinclientsettings VALUES (%s,%s,%s,%s)", rows)
        cur.execute("INSERT INTO thinclientinstances VALUES (1,7,'sessions.browser%'),(1,8,'sessions.browser%')")
        cur.execute("ANALYZE")   # the planner needs row counts after the bulk load
    info = psycopg.conninfo.conninfo_to_dict(uri)
    cfg = DbConfig(db_type="postgres", host=info["host"], port=int(info.get("port") or 5432),
                   name=info["dbname"], user=info["user"], password=info.get("password") or "",
                   schema="rmlogin", sslmode="disable", max_rows=200, statement_timeout_ms=30000)
    yield PostgresBackend(cfg)
    server.cleanup()


def by_setting(out, cls):
    return next(r for r in out["settings"] if r["setting"] == cls)


def test_report_on_postgresql(backend, monkeypatch):
    s._PAGE_CLASSES.clear()
    monkeypatch.setattr(s, "backend", lambda: backend)
    started = time.monotonic()
    out = s.ums_device_settings_report(max_devices=20)
    took = time.monotonic() - started
    assert out["devices_total"] == FLEET + 3 and out["devices_with_device_settings"] == FLEET + 3
    kb = by_setting(out, "userinterface.keyboard.layout")
    assert "kind" not in kb and kb["devices"] == 3 + FLEET // 10
    assert kb["overridden"] == 1 and kb["overridden_by"] == [{"profile": "Tie", "count": 1}]
    assert by_setting(out, "network.dns.hostname")["kind"] == DEVICE_SPECIFIC
    assert by_setting(out, "x.drivers.currentdriver")["kind"] == DEVICE_WRITTEN
    assert by_setting(out, "system.default_apps.browser")["kind"] == NOT_ON_A_PAGE
    # the profile in the recycle bin does not override the taskbar setting
    assert by_setting(out, "windowmanager.wm%.variables.taskbarposition")["active"] == 1
    assert len(out["devices"]) == 20 and out["devices_truncated"] is True
    assert any("comes from the UMS itself" in n for n in out["notes"])
    assert out["devices_with_device_instances"] == 1
    assert "fr_CH" not in json.dumps(out)          # the device in the recycle bin is left out
    print(f"\nreport over {FLEET + 3} devices: {took:.2f} s")
    assert took < 30, took
    text = json.dumps(out, separators=(",", ":"))
    assert len(text) < 12000, len(text)            # the answer stays small on a larger fleet


def test_directory_scope_on_postgresql(backend, monkeypatch):
    monkeypatch.setattr(s, "backend", lambda: backend)
    out = s.ums_device_settings_report(directory="Lab")
    assert out["devices_total"] == 3
    names = {d["device"]: d for d in out["devices"]}
    assert set(names) == {"tc01", "tc02", "tc03"}
    kb = next(e for e in names["tc02"]["settings"] if e["setting"] == "userinterface.keyboard.layout")
    assert kb["status"] == "overridden" and kb["by"] == "profile Tie (directory Test)"
    assert names["tc01"]["device_instances"] == [{"instance_class": "sessions.browser%", "count": 2}]
    full = s.ums_device_settings_report(directory="Fleet", setting_filter="hostname", include_all=True)
    assert full["devices_with_device_settings"] == FLEET // 25
    assert full["devices"][0]["settings"][0]["kind"] == DEVICE_SPECIFIC


def test_pages_of_versions_not_installed_are_ignored(backend, monkeypatch):
    s._PAGE_CLASSES.clear()
    assert "only.in.an.old.version" not in s._setting_classes_on_pages(backend)
    assert "userinterface.keyboard.layout" in s._setting_classes_on_pages(backend)
