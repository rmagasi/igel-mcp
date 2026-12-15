"""Server mode refuses a call that carries no client mode (review M4)."""

import asyncio

import pytest
from mcp.server.mcpserver.exceptions import ToolError

import igel_mcp.server as s
from igel_mcp import context


@pytest.fixture
def server_mode():
    context.set_server_mode(True)
    yield
    context.set_server_mode(False)


def test_stdio_keeps_the_environment_default(monkeypatch):
    monkeypatch.delenv("IGEL_MCP_MODE", raising=False)
    assert s._mode() == "full"
    monkeypatch.setenv("IGEL_MCP_MODE", "imi")
    assert s._mode() == "imi"


def test_server_mode_without_a_client_mode_is_refused(server_mode, monkeypatch):
    monkeypatch.setenv("IGEL_MCP_MODE", "full")          # the environment must not rescue it
    with pytest.raises(ToolError, match="could not be tied to a client token"):
        s._mode()
    assert asyncio.run(s._list_tools_for_client()) == []


def test_server_mode_takes_the_mode_from_the_token(server_mode):
    token = context.CLIENT_MODE.set("imi")
    try:
        assert s._mode() == "imi"
        names = [t.name for t in asyncio.run(s._list_tools_for_client())]
        assert names and not [n for n in names if n.startswith(("ums_", "db_"))]
    finally:
        context.CLIENT_MODE.reset(token)


def test_permission_bound_client_never_gets_the_server_account(server_mode, monkeypatch):
    monkeypatch.setattr(s, "_imi", object())             # a server account is configured
    token = context.CLIENT_MODE.set("imi")
    try:
        with pytest.raises(ToolError, match="sent no UMS account"):
            s.imi_reader()
    finally:
        context.CLIENT_MODE.reset(token)


def test_unknown_mode_value_is_refused(server_mode):
    token = context.CLIENT_MODE.set("admin")
    try:
        with pytest.raises(ToolError):
            s._mode()
    finally:
        context.CLIENT_MODE.reset(token)
