"""What MCP clients receive: one compact JSON text, row cap explained."""

import json

import pytest

import igel_mcp.server as s
from igel_mcp.db.base import QueryResult


class FakeBackend:
    CATALOG_ROWS = 100000

    def __init__(self, tree=None, n_devices=3):
        self.tree = tree or []
        self.n = n_devices

    def cap(self, max_rows):
        return 200 if max_rows is None else min(max_rows, 200)

    def known(self, name, params=None, max_rows=None):
        if name == "ums_summary":
            return QueryResult(["devices"], [[self.n]])
        if name == "list_devices":
            rows = [[i, f"d{i}"] for i in range(self.n)]
            cap = self.cap(max_rows)
            return QueryResult(["tcid", "name"], rows[:cap], truncated=len(rows) > cap)
        if name == "directory_tree":
            return QueryResult(["dirid", "path", "depth", "devices_direct", "profiles"], self.tree)
        if name == "devices_in_directory":
            return QueryResult(["tcid"], [[params["dirid"]]])
        raise AssertionError(name)


@pytest.fixture
def fake(monkeypatch):
    def use(**kw):
        b = FakeBackend(**kw)
        monkeypatch.setattr(s, "backend", lambda: b)
        return b
    return use


def call(name, **args):
    return s.server._tool_manager.get_tool(name).fn(**args)


def test_answer_is_compact_json_text(fake):
    fake()
    text = call("ums_summary")
    assert isinstance(text, str) and "\n" not in text and ": " not in text
    assert json.loads(text)["rows"] == [{"devices": 3}]


def test_no_structured_copy():
    tool = s.server._tool_manager.get_tool("ums_summary")
    assert tool.fn_metadata.output_schema is None


def test_cap_note_at_server_cap(fake, monkeypatch):
    monkeypatch.delenv("IGEL_MCP_MAX_ROWS", raising=False)
    fake(n_devices=500)
    out = json.loads(call("ums_list_devices", max_rows=5000))
    assert out["row_count"] == 200 and out["truncated"] is True
    note = out["notes"][-1]
    assert "at most 200 rows" in note and "IGEL_MCP_MAX_ROWS" in note and "raise max_rows" not in note


def test_cap_note_below_server_cap(fake):
    fake(n_devices=500)
    out = json.loads(call("ums_list_devices", max_rows=20))
    assert "raise max_rows (up to 200)" in out["notes"][-1]


TREE = [[1, "Fleet", 0, 0, None], [2, "Fleet/Site-05", 1, 2, None], [3, "Fleet/Site-05/Kiosk", 2, 5, None],
        [4, "Fleet/Site-06", 1, 1, None], [5, "Fleet/Site-06/Kiosk", 2, 4, None]]


def test_directory_tree_totals(fake):
    fake(tree=TREE)
    rows = {r["path"]: r["devices_total"] for r in s.ums_directory_tree()["rows"]}
    assert rows == {"Fleet": 12, "Fleet/Site-05": 7, "Fleet/Site-05/Kiosk": 5, "Fleet/Site-06": 5,
                    "Fleet/Site-06/Kiosk": 4}


def test_directory_by_unique_name(fake):
    fake(tree=TREE)
    assert s.ums_devices_in_directory("Site-05")["directory"] == "Fleet/Site-05"


def test_directory_name_ambiguous(fake):
    fake(tree=TREE)
    with pytest.raises(Exception, match="matches 2 directories: Fleet/Site-05/Kiosk, Fleet/Site-06/Kiosk"):
        s.ums_devices_in_directory("Kiosk")


def test_internal_lookups_are_never_capped(fake):
    """Regression from the fleet test: internal queries asked for 5000 rows and
    the server cap silently cut them to 200, the directory lookup missed
    directories and effective settings could miss settings."""
    tree = [[1, "Fleet", 0, 0, None]] + [[10 + i, f"Fleet/D{i:03d}", 1, 1, None] for i in range(300)]
    b = fake(tree=tree)
    seen = []
    orig = b.known

    def known(name, params=None, max_rows=None):
        seen.append((name, max_rows))
        return orig(name, params, max_rows)

    b.known = known
    assert s.ums_devices_in_directory("D299")["directory"] == "Fleet/D299"
    assert ("directory_tree", b.CATALOG_ROWS) in seen


def test_portable_result_keeps_catalog_rows():
    from igel_mcp.db.portable_queries import _result

    b = FakeBackend()
    recs = [{"x": i} for i in range(500)]
    assert len(_result(["x"], recs, b.CATALOG_ROWS, b).rows) == 500
    assert len(_result(["x"], recs, None, b).rows) == 200
