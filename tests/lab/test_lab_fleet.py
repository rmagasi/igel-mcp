"""Large-fleet tests against umsdb_fleet: a copy of the lab UMS database with
6,000 synthetic devices, 324 directories and 158 profiles (lab build guide,
section on the fleet test). Run with IGEL_MCP_DB_NAME=umsdb_fleet."""

import json
import time

import pytest

pytestmark = pytest.mark.lab


@pytest.fixture(autouse=True)
def _fleet_only(backend):
    if backend.cfg.name != "umsdb_fleet":
        pytest.skip("fleet test, needs IGEL_MCP_DB_NAME=umsdb_fleet")


@pytest.fixture
def srv(backend):
    import igel_mcp.server as s

    old, s._backend = s._backend, backend
    yield s
    s._backend = old


def wire(s, name, **args):
    return s.server._tool_manager.get_tool(name).fn(**args)


def test_fleet_size(srv):
    rec = srv.ums_summary()["rows"][0]
    assert rec["devices"] >= 6000 and rec["device_directories"] >= 300


def test_every_directory_found(srv):
    with pytest.raises(Exception, match="matches 100 directories"):
        srv.ums_devices_in_directory("Kiosk")
    assert srv.ums_devices_in_directory("Fleet/Site-20/Dept-10")["row_count"] > 0
    assert srv.ums_devices_in_directory("Site-20")["directory"] == "Fleet/Site-20"


def test_directory_totals(srv):
    tree = {r["path"]: r for r in srv.ums_directory_tree(max_rows=200)["rows"]}
    assert tree["Fleet"]["devices_total"] == 6000


def test_effective_settings_sees_all_levels(srv):
    res = srv.ums_effective_settings("fl-00402")
    via = {p["via"] for p in res["profiles_by_priority"]}
    assert any(v.startswith("directory Fleet") or v == "directory Fleet" for v in via)
    assert len(res["profiles_by_priority"]) >= 4


def test_big_query_streams(srv):
    t = time.time()
    out = json.loads(wire(srv, "db_query", sql="SELECT * FROM tclogin"))
    assert out["row_count"] == 200 and out["truncated"] and time.time() - t < 3
    assert "at most 200 rows" in out["notes"][-1]


def test_list_answer_size(srv):
    assert len(wire(srv, "ums_list_devices")) < 60000
