"""Bridge for MCP clients that only start local servers (stdio), such as
Claude Desktop: 'igel-mcp connect <url>' forwards every JSON-RPC message from
stdin to an igel-mcp server in server mode and writes the answers to stdout.

The token comes from IGEL_MCP_CONNECT_TOKEN (best through IGEL_MCP_ENV_FILE),
a private CA from IGEL_MCP_CONNECT_CA_FILE. Nothing else is configured here,
the server decides which tools exist.
"""

from __future__ import annotations

import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from igel_mcp import tlsutil

from igel_mcp.config import ConfigError, load_env_file

SERVER_UNREACHABLE = -32000
TOKEN_REFUSED = -32001


def _config(url: str | None) -> tuple[str, str, str]:
    load_env_file()
    url = (url or os.environ.get("IGEL_MCP_CONNECT_URL", "")).strip()
    if not url:
        raise ConfigError("give the server URL, for example https://ums.example.local:8765/mcp")
    parsed = urlparse(url)
    if parsed.scheme != "https" and parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ConfigError("the server URL must start with https://")
    if not parsed.path or parsed.path == "/":
        url = url.rstrip("/") + "/mcp"
    token = os.environ.get("IGEL_MCP_CONNECT_TOKEN", "").strip()
    if not token:
        raise ConfigError("IGEL_MCP_CONNECT_TOKEN is not set (the token from 'igel-mcp token new')")
    ca = os.environ.get("IGEL_MCP_CONNECT_CA_FILE", "").strip()
    if ca and not Path(ca).expanduser().is_file():
        raise ConfigError(f"IGEL_MCP_CONNECT_CA_FILE {ca!r} not found")
    return url, token, str(Path(ca).expanduser()) if ca else ""


def _ums_account() -> tuple[str, str] | None:
    """The person's own UMS account for a permission-bound client token."""
    user = os.environ.get("IGEL_MCP_CONNECT_UMS_USER", "").strip()
    password = os.environ.get("IGEL_MCP_CONNECT_UMS_PASSWORD", "")
    if bool(user) != bool(password):
        raise ConfigError("set both IGEL_MCP_CONNECT_UMS_USER and IGEL_MCP_CONNECT_UMS_PASSWORD, or neither")
    return (user, password) if user else None


def _ids(msg: Any) -> list[Any]:
    items = msg if isinstance(msg, list) else [msg]
    return [m["id"] for m in items if isinstance(m, dict) and "id" in m and "method" in m]


def _error(id_: Any, code: int, message: str) -> str:
    return json.dumps({"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}})


class Bridge:
    def __init__(self, url: str, token: str, ca_file: str = "", timeout_s: float = 120,
                 out: Any = None, transport: Any = None,
                 ums_account: tuple[str, str] | None = None) -> None:
        import base64

        import httpx

        self.url = url
        self.out = out or sys.stdout.buffer
        self.lock = threading.Lock()
        self.protocol_version: str | None = None
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}
        if ums_account:   # permission-bound client: the server runs IMI calls as this account
            raw = f"{ums_account[0]}:{ums_account[1]}".encode("utf-8")
            headers["IGEL-UMS-Authorization"] = "Basic " + base64.b64encode(raw).decode("ascii")
        self.client = httpx.Client(
            verify=tlsutil.context(ca_file or None), timeout=httpx.Timeout(timeout_s, connect=10),
            transport=transport, headers=headers)

    def write(self, line: str) -> None:
        with self.lock:
            self.out.write(line.encode("utf-8") + b"\n")
            self.out.flush()

    def _emit(self, payload: Any) -> None:
        items = payload if isinstance(payload, list) else [payload]
        for item in items:
            res = item.get("result") if isinstance(item, dict) else None
            if isinstance(res, dict) and "protocolVersion" in res and "serverInfo" in res:
                self.protocol_version = str(res["protocolVersion"])
        self.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    def handle(self, line: str) -> None:
        import httpx

        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            self.write(_error(None, -32700, "parse error"))
            return
        ids = _ids(msg)
        headers = {"MCP-Protocol-Version": self.protocol_version} if self.protocol_version else {}
        try:
            r = self.client.post(self.url, content=line.encode("utf-8"), headers=headers)
        except httpx.HTTPError as exc:
            hint = ""
            if isinstance(exc, (httpx.ConnectTimeout, httpx.ConnectError)):
                hint = (". Check that the server is running and that its firewall allows this PC's address"
                        " (the admin PC list in the server's setup wizard)")
            for i in ids:
                self.write(_error(i, SERVER_UNREACHABLE, f"igel-mcp server {self.url} not reachable: {exc}{hint}"))
            return
        if r.status_code == 202 or not ids and r.status_code < 400:
            return  # notification or response accepted
        if r.status_code == 401:
            try:
                why = r.json().get("error_description") or ""
            except ValueError:
                why = ""
            for i in ids:
                self.write(_error(i, TOKEN_REFUSED, "the igel-mcp server refused the request"
                                  + (f": {why}" if why else ": invalid client token")))
            return
        ctype = r.headers.get("content-type", "")
        try:
            if ctype.startswith("application/json"):
                self._emit(r.json())
                return
            if ctype.startswith("text/event-stream"):
                for raw in r.text.splitlines():
                    if raw.startswith("data:") and raw[5:].strip():
                        self._emit(json.loads(raw[5:].strip()))
                return
        except ValueError:
            pass
        for i in ids:
            self.write(_error(i, SERVER_UNREACHABLE, f"igel-mcp server answered HTTP {r.status_code}"))

    def run(self, stdin: Any = None) -> None:
        stdin = stdin or sys.stdin.buffer
        with ThreadPoolExecutor(max_workers=8) as pool:
            for raw in stdin:
                line = raw.decode("utf-8").strip() if isinstance(raw, bytes) else raw.strip()
                if line:
                    pool.submit(self.handle, line)


def run_connect(url: str | None) -> int:
    try:
        url, token, ca = _config(url)
        account = _ums_account()
    except ConfigError as exc:
        print(f"igel-mcp connect: {exc}", file=sys.stderr)
        return 2
    Bridge(url, token, ca, ums_account=account).run()
    return 0
