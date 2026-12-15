"""Login history is personal data and off unless the admin switches it on (review M10)."""

import pytest
from mcp.server.mcpserver.exceptions import ToolError

import igel_mcp.server as s


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.delenv("IGEL_MCP_ENABLE_TOOLS", raising=False)
    monkeypatch.delenv("IGEL_MCP_DISABLE_TOOLS", raising=False)


def test_login_history_is_off_by_default():
    assert s.switched_off() == {"ums_login_history", "imi_login_history"}


def test_the_admin_switches_it_on_tool_by_tool(monkeypatch):
    monkeypatch.setenv("IGEL_MCP_ENABLE_TOOLS", "ums_login_history; imi_login_history")
    assert s.switched_off() == set()
    monkeypatch.setenv("IGEL_MCP_ENABLE_TOOLS", "imi_login_history")
    assert s.switched_off() == {"ums_login_history"}


def test_any_tool_can_be_switched_off(monkeypatch):
    monkeypatch.setenv("IGEL_MCP_DISABLE_TOOLS", "db_query,db_sample_rows")
    assert {"db_query", "db_sample_rows", "ums_login_history"} <= s.switched_off()
    monkeypatch.setenv("IGEL_MCP_ENABLE_TOOLS", "ums_login_history")
    monkeypatch.setenv("IGEL_MCP_DISABLE_TOOLS", "ums_login_history")      # off wins
    assert "ums_login_history" in s.switched_off()


def test_free_queries_do_not_reach_the_login_table_while_it_is_off(monkeypatch):
    with pytest.raises(ToolError, match="personal data"):
        s._personal_tables_off(["thinclient", "TCLOGIN"])
    s._personal_tables_off(["thinclient", "firmware"])
    monkeypatch.setenv("IGEL_MCP_ENABLE_TOOLS", "ums_login_history")
    s._personal_tables_off(["tclogin"])


def test_both_login_tools_exist_under_the_names_the_switch_uses():
    assert callable(getattr(s, "ums_login_history")) and callable(getattr(s, "imi_login_history"))
    assert s.DEFAULT_OFF == {"ums_login_history", "imi_login_history"}
