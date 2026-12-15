"""Warning or refusal on a UMS schema version igel-mcp was not tested with."""

import json

import pytest

import igel_mcp.server as s
from igel_mcp import schemacheck
from igel_mcp.db.base import DatabaseError, QueryResult

TESTED = schemacheck.TESTED_SCHEMA_VERSIONS[0]


class FakeBackend:
    CATALOG_ROWS = 100000

    def __init__(self, version=TESTED, broken=False):
        self.version = version
        self.broken = broken
        self.summary_calls = 0

    def cap(self, max_rows):
        return 200

    def known(self, name, params=None, max_rows=None):
        if name == "ums_summary":
            self.summary_calls += 1
            if self.broken:
                raise DatabaseError("permission denied")
            return QueryResult(["schema_version", "devices"], [[self.version, 3]])
        if name == "os_versions":
            return QueryResult(["os_version", "devices"], [["12.10.1+2", 3]])
        raise AssertionError(name)


@pytest.fixture
def use(monkeypatch):
    def start(mode="warn", **kw):
        monkeypatch.setenv("IGEL_MCP_SCHEMA_CHECK", mode)
        s._SCHEMA_SEEN.clear()
        b = FakeBackend(**kw)
        monkeypatch.setattr(s, "backend", lambda: b)
        return b
    return start


def call(name, **args):
    return s.server._tool_manager.get_tool(name).fn(**args)


def test_modes(monkeypatch):
    monkeypatch.delenv("IGEL_MCP_SCHEMA_CHECK", raising=False)
    assert schemacheck.mode() == "warn"
    for value, expected in (("STRICT", "strict"), (" off ", "off"), ("nonsense", "warn"), ("", "warn")):
        monkeypatch.setenv("IGEL_MCP_SCHEMA_CHECK", value)
        assert schemacheck.mode() == expected


def test_tested_version_adds_nothing(use):
    use()
    out = json.loads(call("ums_os_versions"))
    assert "notes" not in out and out["rows"] == [{"os_version": "12.10.1+2", "devices": 3}]


def test_untested_version_warns_in_every_database_answer(use):
    use(version="12.16")
    for tool in ("ums_os_versions", "ums_summary"):
        notes = json.loads(call(tool))["notes"]
        assert len(notes) == 1 and "schema version 12.16" in notes[0] and TESTED in notes[0]
        assert "secret" in notes[0] and "IGEL_MCP_SCHEMA_CHECK=strict" in notes[0]


def test_unreadable_version_warns(use):
    use(version=None)
    assert "could not be read" in json.loads(call("ums_os_versions"))["notes"][0]


def test_strict_refuses_database_tools(use):
    use(mode="strict", version="12.16")
    with pytest.raises(Exception, match="switched off.*12.16.*IGEL_MCP_SCHEMA_CHECK=warn"):
        call("ums_os_versions")


def test_strict_lets_a_tested_version_through(use):
    use(mode="strict")
    assert json.loads(call("ums_os_versions"))["row_count"] == 1


def test_off_says_nothing(use):
    b = use(mode="off", version="13.01")
    assert "notes" not in json.loads(call("ums_os_versions"))
    assert b.summary_calls == 0


def test_version_is_read_once_and_again_after_an_hour(use, monkeypatch):
    b = use(version="12.16")
    call("ums_os_versions")
    call("ums_os_versions")
    assert b.summary_calls == 1
    now = s.time.monotonic()
    monkeypatch.setattr(s.time, "monotonic", lambda: now + s._SCHEMA_TTL + 1)
    b.version = TESTED                       # the UMS was updated to a tested version meanwhile
    assert "notes" not in json.loads(call("ums_os_versions"))
    assert b.summary_calls == 2


def test_module_functions_stay_plain(use):
    use(version="12.16")
    assert "notes" not in s.ums_os_versions()      # the note is added for MCP clients only


def test_no_database_configured_leaves_the_tool_error_alone(monkeypatch):
    monkeypatch.setenv("IGEL_MCP_SCHEMA_CHECK", "warn")

    def no_backend():
        raise s.ToolError("no UMS database configured")
    monkeypatch.setattr(s, "backend", no_backend)
    with pytest.raises(Exception, match="no UMS database configured"):
        call("ums_os_versions")


def test_check_command_reports_the_version(use, monkeypatch, capsys):
    monkeypatch.setattr(s, "_sources", lambda: (True, False))
    monkeypatch.delenv("IGEL_MCP_ENV_FILE", raising=False)

    class Summary(FakeBackend):
        product_name = display_name = "Test DB"

        def known(self, name, params=None, max_rows=None):
            return QueryResult(["schema_version", "devices", "devices_connected"], [[self.version, 3, 2]])

    for mode, version, rc, text in (("warn", TESTED, 0, None), ("warn", "12.16", 0, "tested with"),
                                    ("strict", "12.16", 1, "switched off"), ("off", "12.16", 0, None)):
        monkeypatch.setenv("IGEL_MCP_SCHEMA_CHECK", mode)
        b = Summary(version=version)
        monkeypatch.setattr(s, "backend", lambda b=b: b)
        assert s._check() == rc
        err = capsys.readouterr().err
        assert f"UMS schema {version}" in err
        assert (text in err) if text else ("tested with" not in err and "switched off" not in err)
