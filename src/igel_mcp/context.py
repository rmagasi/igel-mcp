"""Per-call context shared by stdio and server mode."""

from __future__ import annotations

import contextvars
import logging

#: client name from the bearer token in server mode, "stdio" otherwise
CLIENT: contextvars.ContextVar[str] = contextvars.ContextVar("igel_mcp_client", default="stdio")

#: mode of the server-mode client ("full" or "imi"), None outside server mode
#: (then IGEL_MCP_MODE decides)
CLIENT_MODE: contextvars.ContextVar[str | None] = contextvars.ContextVar("igel_mcp_mode", default=None)

#: True once this process serves clients over HTTP. From then on a call without
#: a client mode is refused instead of treated as a full client.
_SERVER_MODE = False


def set_server_mode(on: bool = True) -> None:
    global _SERVER_MODE
    _SERVER_MODE = on


def in_server_mode() -> bool:
    return _SERVER_MODE


#: (user, password) the permission-bound client sent for its IMI calls. Never logged.
UMS_ACCOUNT: contextvars.ContextVar[tuple[str, str] | None] = contextvars.ContextVar(
    "igel_mcp_ums_account", default=None)

#: one line per tool call: client, tool, ok or error, duration. Never arguments or results.
CALL_LOG = logging.getLogger("igel_mcp.calls")
