"""Fleet-wide report of settings stored on devices."""

import json

import pytest

import igel_mcp.server as s
from igel_mcp.db import portable_queries, postgres_queries
from igel_mcp.db.base import QueryResult, bind
from igel_mcp.fleet_settings import (DEVICE_SPECIFIC, DEVICE_WRITTEN, KNOWN_LIST, NOT_ON_A_PAGE, ReportError, as_text,
                                     build_report, classes_on_pages, classify)

DIRS = [
    {"dirid": 1, "name": "Lab", "memberof": None},
    {"dirid": 2, "name": "Office", "memberof": 1},
    {"dirid": 3, "name": "Test", "memberof": 1},
    {"dirid": 4, "name": "Other", "memberof": None},
    {"dirid": 5, "name": "Office", "memberof": 4},
]
DEVICE_DIRS = [{"tcid": 10, "dirid": 2}, {"tcid": 11, "dirid": 3}, {"tcid": 12, "dirid": 5},
               {"tcid": 13, "dirid": 3}]
DIR_PROFILES = [{"dirid": 1, "profileid": 100, "name": "Base", "is_master_profile": False}]
DIRECT = [{"tcid": 11, "profileid": 101, "name": "Kiosk", "is_master_profile": False}]
PROFILE_SETTINGS = [
    {"profileid": 100, "classname": "userinterface.keyboard.layout", "instancenr": -1, "pvalue": "<de_DE>"},
    {"profileid": 101, "classname": "userinterface.keyboard.layout", "instancenr": -1, "pvalue": "<fr_CH>"},
]


def setting(tcid, name, cls, value, nr=-1):
    return {"tcid": tcid, "name": name, "classname": cls, "instancenr": nr, "pvalue": value}


DEVICE_SETTINGS = [
    setting(10, "tc01", "userinterface.keyboard.layout", "<de_CH>"),
    setting(10, "tc01", "userinterface.screensaver.timeout", "<edge>"),
    setting(10, "tc01", "x.drivers.currentdriver", "<vmware>"),
    setting(11, "tc02", "userinterface.keyboard.layout", "<de_CH>"),
    setting(12, "tc03", "userinterface.screensaver.timeout", "<igel-minibrowser>"),
    setting(13, "tc04", "x.drivers.currentdriver", "<vmware>"),
]


def report(**kw):
    args = dict(devices_total=4)
    args.update(kw)
    return build_report(DEVICE_SETTINGS, DEVICE_DIRS, DIRECT, DIRS, DIR_PROFILES,
                        PROFILE_SETTINGS, **args)


def by_name(out, name):
    return next(d for d in out["devices"] if d["device"] == name)


def by_setting(out, cls):
    return next(r for r in out["settings"] if r["setting"] == cls)


def test_active_without_a_profile_setting():
    out = report()
    browser = next(e for e in by_name(out, "tc01")["settings"]
                   if e["setting"] == "userinterface.screensaver.timeout")
    assert browser == {"setting": "userinterface.screensaver.timeout", "value": "<edge>", "status": "active"}
    assert by_name(out, "tc03")["settings"][0]["status"] == "active"   # Base is not above Other/Office


def test_overridden_by_inherited_profile():
    kb = next(e for e in by_name(report(), "tc01")["settings"]
              if e["setting"] == "userinterface.keyboard.layout")
    assert kb["status"] == "overridden"
    assert kb["by"] == "profile Base (directory Lab)" and kb["profile_value"] == "<de_DE>"


def test_closest_profile_is_named():
    kb = by_name(report(), "tc02")["settings"][0]
    assert kb["by"] == "profile Kiosk (device)" and kb["profile_value"] == "<fr_CH>"


def test_summary_counts_and_values():
    out = report()
    assert out["devices_total"] == 4 and out["devices_with_device_settings"] == 4
    kb = by_setting(out, "userinterface.keyboard.layout")
    assert (kb["devices"], kb["active"], kb["overridden"]) == (2, 0, 2)
    assert kb["values"] == [{"value": "<de_CH>", "count": 2}]
    assert sorted((o["profile"], o["count"]) for o in kb["overridden_by"]) == [("Base", 1), ("Kiosk", 1)]
    browser = by_setting(out, "userinterface.screensaver.timeout")
    assert (browser["devices"], browser["active"], browser["overridden"]) == (2, 2, 0)
    assert out["settings"][0]["devices"] >= out["settings"][-1]["devices"]


def test_device_reported_settings_are_flagged_and_left_out_of_the_list():
    out = report()
    assert by_setting(out, "x.drivers.currentdriver")["kind"] == KNOWN_LIST
    assert [d["device"] for d in out["devices"]] == ["tc01", "tc02", "tc03"]
    assert all(e["setting"] != "x.drivers.currentdriver" for e in by_name(out, "tc01")["settings"])
    assert any("1 devices carry only such settings" in n for n in out["notes"])
    assert out["settings"][-1]["setting"] == "x.drivers.currentdriver"   # person-made settings first
    full = report(include_all=True)
    assert [d["device"] for d in full["devices"]] == ["tc01", "tc02", "tc03", "tc04"]
    assert by_name(full, "tc04")["settings"][0]["kind"] == KNOWN_LIST


def test_directory_scope_includes_subdirectories():
    out = report(directory="Lab")
    assert out["directory"] == "Lab" and out["devices_total"] == 3
    assert [d["device"] for d in out["devices"]] == ["tc01", "tc02"]
    assert by_setting(out, "userinterface.screensaver.timeout")["devices"] == 1
    assert report(directory="Other/Office")["devices_total"] == 1
    assert report(directory="3")["directory"] == "Lab/Test"


def test_directory_errors():
    with pytest.raises(ReportError, match="matches 2 directories"):
        report(directory="Office")
    with pytest.raises(ReportError, match="no device directory"):
        report(directory="Nowhere")


def test_setting_filter():
    out = report(setting_filter="Keyboard")
    assert [r["setting"] for r in out["settings"]] == ["userinterface.keyboard.layout"]
    assert out["devices_with_device_settings"] == 2 and out["setting_filter"] == "Keyboard"


def test_secret_values_are_masked():
    rows = [setting(10, "tc01", "auth.login.autologin.password", "<001ABCDEF>")]
    out = build_report(rows, DEVICE_DIRS, [], DIRS, [], [])
    assert "001ABCDEF" not in json.dumps(out)
    assert out["devices"][0]["settings"][0]["value"] == out["settings"][0]["values"][0]["value"]


def test_device_cap():
    out = report(max_devices=2)
    assert len(out["devices"]) == 2 and out["devices_truncated"] is True
    assert any("Only the first 2 of 3 devices" in n for n in out["notes"])
    assert by_setting(out, "userinterface.screensaver.timeout")["devices"] == 2   # summary covers all


def test_fixed_instance_number_and_device_instances():
    rows = [setting(10, "tc01", "sessions.x%.name", "<a>", nr=2)]
    inst = [{"tcid": 10, "instance_class": "sessions.browser%", "n": 2},
            {"tcid": 11, "instance_class": "sessions.browser%", "n": 1}]
    out = build_report(rows, DEVICE_DIRS, [], DIRS, [], [], inst)
    dev = out["devices"][0]
    assert dev["settings"][0]["instance"] == 2
    assert dev["device_instances"] == [{"instance_class": "sessions.browser%", "count": 2}]
    assert out["devices_with_device_instances"] == 2


def test_same_names_in_both_query_catalogs():
    fleet = {n for n in portable_queries.QUERIES if n.startswith("fleet_")}
    assert fleet == {n for n in postgres_queries.QUERIES if n.startswith("fleet_")}
    assert len(fleet) == 18


def test_class_list_expands_for_odbc_and_jdbc():
    sql, args = bind(portable_queries.QUERIES["fleet_profile_settings"], {"classes": ["a", "b", "c"]})
    assert "IN (?, ?, ?)" in sql and args == ["a", "b", "c"]


PAGE_BASE = b"""{"ui.keyboard":{"elements":{"0":{"type":"generic",
  "paramId":"userinterface.keyboard.layout"},"1":{"paramId":"network.dns.hostname"},
  "2":{"paramId":"userinterface.screensaver.timeout"}},"title":"Keyboard 1.0"}}"""
PAGE_EDGE = '{"app.edge.global":{"elements":{"0":{"paramId":"app.edge.mimetype.default_browser"},' \
            '"1":{"dependencies":[{"dependentParamId":"app.edge.global.secure_mode"}]}}}}'
PAGES = {7: PAGE_BASE, 9: memoryview(PAGE_EDGE.encode())}


def test_classes_on_pages_and_cell_types():
    base = classes_on_pages(as_text(PAGE_BASE))
    assert {"userinterface.keyboard.layout", "network.dns.hostname"} <= base
    assert "ui.keyboard" in base and "Keyboard 1.0" not in base and "generic" not in base
    edge = classes_on_pages(as_text(PAGES[9]))
    assert {"app.edge.mimetype.default_browser", "app.edge.global.secure_mode"} <= edge
    assert as_text(None) is None and as_text(PAGE_EDGE) == PAGE_EDGE and as_text(object()) is None
    assert classes_on_pages(as_text(bytes(500))) == frozenset()   # Derby returns a blob as zero bytes


def test_classify_three_kinds():
    on_pages = {"userinterface.keyboard.layout", "network.dns.hostname"}
    kinds = classify(["userinterface.keyboard.layout", "network.dns.hostname",
                      "system.default_apps.browser", "x.drivers.currentdriver"],
                     {"network.dns.hostname", "x.drivers.currentdriver"}, on_pages)
    assert kinds == {"network.dns.hostname": DEVICE_SPECIFIC,
                     "x.drivers.currentdriver": DEVICE_WRITTEN,
                     "system.default_apps.browser": NOT_ON_A_PAGE}
    # without the pages only the UMS list is known
    assert classify(["x.drivers.currentdriver"], {"x.drivers.currentdriver"}, None) == {
        "x.drivers.currentdriver": DEVICE_SPECIFIC}


def test_classify_without_pages_uses_the_short_list():
    kinds = classify(["userinterface.keyboard.layout", "system.default_apps.browser", "some.other.thing"],
                     set(), None)
    assert kinds == {"system.default_apps.browser": KNOWN_LIST}


def test_report_notes_say_where_the_rule_comes_from():
    kinds = {"x.drivers.currentdriver": DEVICE_SPECIFIC}
    out = report(kinds=kinds, pages_read=True)
    assert any("comes from the UMS itself" in n for n in out["notes"])
    assert by_setting(out, "x.drivers.currentdriver")["kind"] == DEVICE_SPECIFIC
    assert any("could not be read" in n for n in report()["notes"])


class FakeBackend:
    CATALOG_ROWS = 100000

    def __init__(self, n_classes=0, pages=None, broken=False):
        self.calls = []
        self.pages = PAGES if pages is None else pages
        self.broken = broken
        self.raw_calls = []
        self.extra = [setting(10, "tc01", f"custom.setting{i:04d}", "<x>") for i in range(n_classes)]

    def known(self, name, params=None, max_rows=None):
        assert max_rows == self.CATALOG_ROWS
        self.calls.append((name, params))
        data = {
            "fleet_device_settings": DEVICE_SETTINGS + self.extra,
            "fleet_device_dirs": DEVICE_DIRS, "fleet_direct_profiles": DIRECT,
            "fleet_dirs": DIRS, "fleet_dir_profiles": DIR_PROFILES,
            "fleet_device_instances": [], "fleet_device_count": [{"n": 4}],
            "fleet_machine_specific": [{"classname": "network.dns.hostname"}],
            "fleet_page_versions": [{"app_version_id": v} for v in self.pages],
            "fleet_profile_settings": [r for r in PROFILE_SETTINGS
                                       if r["classname"] in (params or {}).get("classes", [])],
        }[name]
        cols = list(data[0]) if data else ["x"]
        return QueryResult(cols, [[r[c] for c in cols] for r in data])

    def known_raw(self, name, params=None):
        assert name == "fleet_pages"
        self.raw_calls.append(list(params["ids"]))
        if self.broken:
            raise RuntimeError("no such table")
        return [{"app_version_id": v, "pagedesc": self.pages[v]} for v in params["ids"]]


def test_tool_end_to_end(monkeypatch):
    b = FakeBackend()
    monkeypatch.setattr(s, "backend", lambda: b)
    out = s.ums_device_settings_report()
    assert out["devices_total"] == 4 and by_name(out, "tc02")["settings"][0]["status"] == "overridden"
    text = s.server._tool_manager.get_tool("ums_device_settings_report").fn(directory="Lab")
    assert json.loads(text)["directory"] == "Lab"


def test_tool_asks_for_profile_settings_in_chunks(monkeypatch):
    b = FakeBackend(n_classes=1200)
    monkeypatch.setattr(s, "backend", lambda: b)
    s.ums_device_settings_report()
    sizes = [len(p["classes"]) for n, p in b.calls if n == "fleet_profile_settings"]
    assert sizes == [500, 500, 203]


def test_tool_filter_limits_the_profile_lookup(monkeypatch):
    b = FakeBackend(n_classes=30)
    monkeypatch.setattr(s, "backend", lambda: b)
    s.ums_device_settings_report(setting_filter="keyboard")
    asked = [p["classes"] for n, p in b.calls if n == "fleet_profile_settings"]
    assert asked == [["userinterface.keyboard.layout"]]


def test_tool_unknown_directory_is_a_tool_error(monkeypatch):
    monkeypatch.setattr(s, "backend", lambda: FakeBackend())
    with pytest.raises(Exception, match="no device directory"):
        s.ums_device_settings_report(directory="Nowhere")


def test_default_browser_row_counts_as_written_by_the_system():
    rows = [setting(10, "tc01", "system.default_apps.browser", "<edge>")]
    out = build_report(rows, DEVICE_DIRS, [], DIRS, [], [])
    assert out["settings"][0]["kind"] == KNOWN_LIST and out["devices"] == []


def test_tool_uses_the_pages_and_the_machine_specific_table(monkeypatch):
    s._PAGE_CLASSES.clear()
    extra = [setting(13, "tc04", "network.dns.hostname", "<tc04>"),
             setting(13, "tc04", "system.default_apps.browser", "<edge>")]
    b = FakeBackend()
    b.extra = extra
    monkeypatch.setattr(s, "backend", lambda: b)
    out = s.ums_device_settings_report()
    assert by_setting(out, "network.dns.hostname")["kind"] == DEVICE_SPECIFIC
    assert by_setting(out, "system.default_apps.browser")["kind"] == NOT_ON_A_PAGE
    assert by_setting(out, "x.drivers.currentdriver")["kind"] == NOT_ON_A_PAGE
    assert "kind" not in by_setting(out, "userinterface.keyboard.layout")
    assert "kind" not in by_setting(out, "userinterface.screensaver.timeout")
    assert [d["device"] for d in out["devices"]] == ["tc01", "tc02", "tc03"]
    assert any("comes from the UMS itself" in n for n in out["notes"])
    assert b.raw_calls == [[7, 9]]
    s.ums_device_settings_report()            # page descriptions are read once per app version
    assert b.raw_calls == [[7, 9]]
    full = s.ums_device_settings_report(include_all=True)
    assert {e["setting"] for e in by_name(full, "tc04")["settings"]} == {
        "network.dns.hostname", "system.default_apps.browser", "x.drivers.currentdriver"}


def test_tool_falls_back_when_pages_cannot_be_read(monkeypatch):
    for kw in ({"broken": True}, {"pages": {}}, {"pages": {7: bytes(300)}}):
        s._PAGE_CLASSES.clear()
        b = FakeBackend(**kw)
        monkeypatch.setattr(s, "backend", lambda b=b: b)
        out = s.ums_device_settings_report()
        assert by_setting(out, "x.drivers.currentdriver")["kind"] == KNOWN_LIST, kw
        assert "kind" not in by_setting(out, "userinterface.keyboard.layout")
        assert any("could not be read" in n for n in out["notes"])


def test_instance_settings_missing_from_the_pages_stay_listed():
    kinds = classify(["app.edge.sessions.edge%.autostart", "network.interfaces.ethernet.device%.ipaddr"],
                     {"network.interfaces.ethernet.device%.ipaddr"}, {"userinterface.keyboard.layout"})
    assert kinds == {"network.interfaces.ethernet.device%.ipaddr": DEVICE_SPECIFIC}


def test_derby_blob_content_only_for_raw_reads():
    from igel_mcp.db.derby import _blob_bytes

    class Blob:
        def __init__(self, data):
            self.data = data

        def length(self):
            return len(self.data)

        def getBytes(self, start, size):
            assert start == 1
            return self.data[:size]

    assert _blob_bytes(Blob(b'{"paramId":"a.b"}')) == b'{"paramId":"a.b"}'
    assert _blob_bytes(Blob(b"")) == b""
