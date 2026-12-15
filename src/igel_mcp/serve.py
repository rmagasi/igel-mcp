"""Server mode: the same read-only tools over MCP streamable HTTP.

TLS is required unless igel-mcp listens on the loopback address only. Every
request needs a bearer token from 'igel-mcp token new', checked before the
request reaches the MCP layer. The Host header must be one of the configured
names (DNS rebinding protection). Stateless, JSON answers: every tool is one
request and one answer.
"""

from __future__ import annotations

import base64
import binascii
import ipaddress
import json
import logging
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from igel_mcp.config import ConfigError, _int, load_env_file
from igel_mcp.context import CALL_LOG, CLIENT, CLIENT_MODE, UMS_ACCOUNT, set_server_mode
from igel_mcp.tokens import Client, client_for, parse_tokens

LOG = logging.getLogger("igel_mcp.serve")
MCP_PATH = "/mcp"
#: request header with the UMS account of a permission-bound client (Basic, base64)
UMS_HEADER = b"igel-ums-authorization"


@dataclass(frozen=True)
class HttpConfig:
    host: str
    port: int
    cert: str
    key: str
    names: tuple[str, ...]
    tokens: dict[str, Client]
    log_file: str

    @property
    def tls(self) -> bool:
        return bool(self.cert)

    @property
    def url(self) -> str:
        return f"{'https' if self.tls else 'http'}://{self.names[0]}:{self.port}{MCP_PATH}"

    def __repr__(self) -> str:  # token hashes stay out of logs
        return (f"HttpConfig(host={self.host!r}, port={self.port}, tls={self.tls}, "
                f"names={self.names!r}, clients={_clients(self.tokens)!r})")


def _clients(tokens: dict[str, Client]) -> list[str]:
    return sorted(c.name + (" (imi)" if c.mode == "imi" else "") for c in tokens.values())


def _basic(value: bytes | None) -> tuple[str, str] | None:
    """(user, password) from 'Basic base64(user:password)', None when malformed."""
    if not value or value[:6].lower() != b"basic ":
        return None
    try:
        user, sep, password = base64.b64decode(value[6:].strip(), validate=True).decode("utf-8").partition(":")
    except (binascii.Error, UnicodeDecodeError, ValueError):
        return None
    return (user, password) if sep and user and password else None


def _loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def load_http_config(default_log: str = "") -> HttpConfig:
    load_env_file()
    host = os.environ.get("IGEL_MCP_HTTP_HOST", "127.0.0.1").strip() or "127.0.0.1"
    port = _int("IGEL_MCP_HTTP_PORT", 8765, 1, 65535)
    cert = os.environ.get("IGEL_MCP_HTTP_CERT", "").strip()
    key = os.environ.get("IGEL_MCP_HTTP_KEY", "").strip()
    if bool(cert) != bool(key):
        raise ConfigError("set both IGEL_MCP_HTTP_CERT and IGEL_MCP_HTTP_KEY")
    if not cert and not _loopback(host):
        raise ConfigError(f"TLS is required when listening on {host}: set IGEL_MCP_HTTP_CERT "
                          "and IGEL_MCP_HTTP_KEY (PEM files)")
    for name, path in (("IGEL_MCP_HTTP_CERT", cert), ("IGEL_MCP_HTTP_KEY", key)):
        if path and not Path(path).is_file():
            raise ConfigError(f"{name} {path!r} not found")
    try:
        tokens = parse_tokens(os.environ.get("IGEL_MCP_HTTP_TOKENS", ""))
    except ValueError as exc:
        raise ConfigError(f"IGEL_MCP_HTTP_TOKENS: {exc}") from None
    if not tokens:
        raise ConfigError("no client tokens: create one with 'igel-mcp token new <client>' and put "
                          "the name:hash line in IGEL_MCP_HTTP_TOKENS")
    if any(c.mode == "imi" for c in tokens.values()) and not os.environ.get("IGEL_MCP_IMI_URL", "").strip():
        raise ConfigError("a permission-bound (imi) client token needs the IMI: set IGEL_MCP_IMI_URL")
    raw_names = os.environ.get("IGEL_MCP_HTTP_NAMES", "")
    names = [n.strip().lower() for n in raw_names.split(",") if n.strip()]
    if not names:
        names = [host] + (["localhost", "127.0.0.1"] if _loopback(host) else [])
    return HttpConfig(host=host, port=port, cert=cert, key=key, names=tuple(dict.fromkeys(names)),
                      tokens=tokens, log_file=os.environ.get("IGEL_MCP_HTTP_LOG", "").strip() or default_log)


class TokenGate:
    """ASGI wrapper: no valid bearer token, no MCP."""

    def __init__(self, app: Any, tokens: dict[str, Client]) -> None:
        self.app = app
        self.tokens = tokens
        self.seen: dict[str, str] = {}

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] != "http":          # lifespan
            await self.app(scope, receive, send)
            return
        header = next((v for k, v in scope.get("headers", []) if k == b"authorization"), None)
        client = client_for(header, self.tokens)
        peer = (scope.get("client") or ("?",))[0]
        if client is None:
            LOG.warning("refused request from %s: %s bearer token", peer,
                        "missing" if header is None else "invalid")
            await _refuse(send, "a valid igel-mcp client token is required")
            return
        if client.expired():
            LOG.warning("refused request from %s for %s: token expired on %s", peer, client.name, client.until)
            await _refuse(send, f"the igel-mcp client token expired on {client.until}, ask the "
                                "igel-mcp admin for a new client file")
            return
        today = time.strftime("%Y-%m-%d")
        if self.seen.get(client.name) != today:      # one line per client and day: last use
            self.seen[client.name] = today
            LOG.info("client %s active today, from %s%s", client.name, peer,
                     f", token valid until {client.until}" if client.until else "")
        account = None
        if client.mode == "imi":
            account = _basic(next((v for k, v in scope.get("headers", []) if k == UMS_HEADER), None))
            if account is None:
                LOG.warning("refused request from %s for %s: permission-bound client sent no UMS account",
                            peer, client.name)
                await _refuse(send, "this client is permission-bound: send its UMS account "
                                    "(IGEL_MCP_CONNECT_UMS_USER and IGEL_MCP_CONNECT_UMS_PASSWORD)")
                return
        tokens = (CLIENT.set(client.name), CLIENT_MODE.set(client.mode), UMS_ACCOUNT.set(account))
        try:
            await self.app(scope, receive, send)
        finally:
            UMS_ACCOUNT.reset(tokens[2])
            CLIENT_MODE.reset(tokens[1])
            CLIENT.reset(tokens[0])


async def _refuse(send: Any, description: str) -> None:
    body = json.dumps({"error": "invalid_token", "error_description": description}).encode()
    await send({"type": "http.response.start", "status": 401, "headers": [
        (b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()),
        (b"www-authenticate", b'Bearer realm="igel-mcp"')]})
    await send({"type": "http.response.body", "body": body})


def build_app(cfg: HttpConfig) -> Any:
    from mcp.server.transport_security import TransportSecuritySettings

    from igel_mcp.server import server

    hosts = [h for n in cfg.names for h in (n, f"{n}:{cfg.port}")]
    security = TransportSecuritySettings(enable_dns_rebinding_protection=True,
                                         allowed_hosts=hosts, allowed_origins=[])
    app = server.streamable_http_app(streamable_http_path=MCP_PATH, json_response=True,
                                     stateless_http=True, transport_security=security,
                                     host=cfg.host)
    return TokenGate(app, cfg.tokens)


def _setup_logging(cfg: HttpConfig) -> None:
    handler: logging.Handler = (logging.FileHandler(cfg.log_file, encoding="utf-8")
                                if cfg.log_file else logging.StreamHandler(sys.stderr))
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    for logger in (LOG, CALL_LOG):
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    # The SDK logs every stateless request ("Terminating session") and tool
    # error texts at INFO, error texts can quote query parts. Warnings only.
    logging.getLogger("mcp").setLevel(logging.WARNING)


def prepare_server(default_log: str = "") -> Any:
    """Settings, logging and tools for server mode. Returns a uvicorn.Server,
    ready to run() and stoppable from another thread (should_exit), which the
    Windows service uses. Raises ConfigError."""
    import uvicorn

    from igel_mcp import __version__
    from igel_mcp.server import _select_tools, _sources, server

    cfg = load_http_config(default_log)
    _setup_logging(cfg)
    set_server_mode()
    _select_tools()
    db_on, imi_on = _sources()
    LOG.info("igel-mcp %s serving %s for %s, database %s, IMI %s, %d tools", __version__, cfg.url,
             ", ".join(_clients(cfg.tokens)), "on" if db_on else "off",
             "on" if imi_on else "off", len(server._tool_manager.list_tools()))
    return uvicorn.Server(uvicorn.Config(
        build_app(cfg), host=cfg.host, port=cfg.port,
        ssl_certfile=cfg.cert or None, ssl_keyfile=cfg.key or None,
        log_config=None, log_level="warning", access_log=False,
        server_header=False, proxy_headers=False, lifespan="on"))


def run_serve() -> int:
    try:
        srv = prepare_server()
    except ConfigError as exc:
        print(f"igel-mcp serve: {exc}", file=sys.stderr)
        return 2
    srv.run()
    return 0
