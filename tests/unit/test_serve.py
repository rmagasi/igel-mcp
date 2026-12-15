"""Server mode and the connect bridge, against a real HTTP server on loopback."""

import io
import json
import logging
import socket
import threading
import time

import httpx
import pytest

from igel_mcp.config import ConfigError
from igel_mcp.connect import TOKEN_REFUSED, Bridge
from igel_mcp.serve import HttpConfig, build_app, load_http_config
from igel_mcp.tokens import client_for, new_token, parse_tokens, token_hash

TOKEN, ENTRY = new_token("tester")
IMI_TOKEN, IMI_ENTRY = new_token("restricted", "imi")
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "pytest", "version": "1"}}}


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    import os

    for key in list(os.environ):
        if key.startswith("IGEL_MCP_"):
            monkeypatch.delenv(key)


def test_token_roundtrip():
    tokens = parse_tokens(ENTRY + ", other:" + "0" * 64)
    assert client_for(b"Bearer " + TOKEN.encode(), tokens).name == "tester"
    assert client_for(b"bearer " + TOKEN.encode(), tokens).mode == "full"
    assert client_for(b"Bearer wrong", tokens) is None
    assert client_for(None, tokens) is None
    assert client_for(b"Basic " + TOKEN.encode(), tokens) is None
    assert ENTRY.endswith(token_hash(TOKEN)) and TOKEN not in ENTRY


@pytest.mark.parametrize("raw", ["tester", "tester:abc", "a b:" + "0" * 64,
                                 "x:" + "0" * 64 + ",x:" + "1" * 64, "x:" + "0" * 64 + ":admin",
                                 "x:" + "0" * 64 + ":imi:extra"])
def test_bad_token_entries(raw):
    with pytest.raises(ValueError):
        parse_tokens(raw)


def test_tls_required_off_loopback(monkeypatch):
    monkeypatch.setenv("IGEL_MCP_HTTP_HOST", "0.0.0.0")
    monkeypatch.setenv("IGEL_MCP_HTTP_TOKENS", ENTRY)
    with pytest.raises(ConfigError, match="TLS is required"):
        load_http_config()


def test_tokens_required(monkeypatch):
    with pytest.raises(ConfigError, match="no client tokens"):
        load_http_config()


def test_config_repr_hides_hashes(monkeypatch):
    monkeypatch.setenv("IGEL_MCP_HTTP_TOKENS", ENTRY)
    cfg = load_http_config()
    assert cfg.names == ("127.0.0.1", "localhost") and "tester" in repr(cfg)
    assert token_hash(TOKEN) not in repr(cfg)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def live():
    import uvicorn

    from igel_mcp import context

    # as in prepare_server: calls without a client mode are refused, so every
    # tool call below also proves that the mode from the token reaches the tool
    context.set_server_mode(True)
    port = _free_port()
    cfg = HttpConfig(host="127.0.0.1", port=port, cert="", key="", names=("127.0.0.1", "localhost"),
                     tokens=parse_tokens(ENTRY + "," + IMI_ENTRY), log_file="")
    server = uvicorn.Server(uvicorn.Config(build_app(cfg), host="127.0.0.1", port=port,
                                           log_config=None, log_level="warning", lifespan="on"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}/mcp"
    server.should_exit = True
    thread.join(5)
    context.set_server_mode(False)


def post(url, body, token=TOKEN, host=None):
    headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if host:
        headers["Host"] = host
    return httpx.post(url, json=body, headers=headers, timeout=10)


def test_no_token_401(live):
    r = post(live, INIT, token=None)
    assert r.status_code == 401 and "Bearer" in r.headers["www-authenticate"]


def test_wrong_token_401(live):
    assert post(live, INIT, token="igmcp_wrong").status_code == 401


def test_foreign_host_refused(live):
    r = post(live, INIT, host="evil.example")
    assert r.status_code in (400, 421)


def test_initialize_and_list_tools(live):
    r = post(live, INIT)
    assert r.status_code == 200 and r.json()["result"]["serverInfo"]["name"] == "igel-mcp"
    r = post(live, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = {t["name"] for t in r.json()["result"]["tools"]}
    assert "ums_summary" in names


def test_call_log_names_the_client(live, caplog, monkeypatch):
    import igel_mcp.server as s

    monkeypatch.setattr(s, "_backend", None)   # lab tests may leave a live backend behind
    caplog.set_level(logging.INFO, logger="igel_mcp.calls")
    r = post(live, {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {"name": "ums_summary", "arguments": {}}})
    assert r.json()["result"]["isError"] is True   # no database configured in unit tests
    # the error is the missing database, not the fail-closed refusal: the mode
    # from the token reached the tool
    assert "could not be tied to a client token" not in r.text
    assert "configur" in r.text
    line = next(rec.getMessage() for rec in caplog.records if "ums_summary" in rec.getMessage())
    assert "client=tester" in line and " error " in line


def run_bridge(url, token, lines):
    out = io.BytesIO()
    b = Bridge(url, token, out=out)
    b.run(stdin=[json.dumps(m).encode() for m in lines])
    return [json.loads(l) for l in out.getvalue().decode().splitlines()]


def test_bridge_end_to_end(live):
    answers = run_bridge(live, TOKEN, [INIT])
    assert answers[0]["result"]["serverInfo"]["name"] == "igel-mcp"
    answers = run_bridge(live, TOKEN, [
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 7, "method": "tools/list"}])
    assert len(answers) == 1 and answers[0]["id"] == 7 and answers[0]["result"]["tools"]


def test_bridge_reports_refused_token(live):
    answers = run_bridge(live, "igmcp_wrong", [INIT])
    assert answers[0]["id"] == 1 and answers[0]["error"]["code"] == TOKEN_REFUSED


def test_bridge_reports_unreachable_server():
    answers = run_bridge(f"http://127.0.0.1:{_free_port()}/mcp", TOKEN, [INIT])
    assert answers[0]["error"]["code"] == -32000 and "not reachable" in answers[0]["error"]["message"]
    assert "firewall allows this PC" in answers[0]["error"]["message"]


def test_sdk_info_logs_off_in_server_mode(tmp_path):
    from igel_mcp.serve import _setup_logging

    cfg = HttpConfig(host="127.0.0.1", port=1, cert="", key="", names=("127.0.0.1",),
                     tokens={}, log_file=str(tmp_path / "x.log"))
    _setup_logging(cfg)
    assert not logging.getLogger("mcp.server.streamable_http").isEnabledFor(logging.INFO)
    assert logging.getLogger("mcp.server.transport_security").isEnabledFor(logging.WARNING)
    assert logging.getLogger("igel_mcp.calls").isEnabledFor(logging.INFO)


# -- Skills over MCP (SEP-2640) -------------------------------------------------

SKILL_URI = "skill://igel-ums/SKILL.md"


def rpc(url, method, params=None, id_=1, version="2025-06-18"):
    body = {"jsonrpc": "2.0", "id": id_, "method": method, "params": params or {}}
    headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json",
               "Authorization": f"Bearer {TOKEN}", "MCP-Protocol-Version": version}
    return httpx.post(url, json=body, headers=headers, timeout=10).json()


MODERN_META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
               "io.modelcontextprotocol/clientCapabilities": {}}


def modern(url, method, params=None):
    """A 2026-07-28 request: envelope in _meta, method in the Mcp-Method header."""
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": {**(params or {}), "_meta": MODERN_META}}
    headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json",
               "Authorization": f"Bearer {TOKEN}", "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": method}
    return httpx.post(url, json=body, headers=headers, timeout=10).json()


def test_skills_capability_declared(live):
    """Extensions (SEP-2133) exist from protocol 2026-07-28 on, the SDK leaves the
    field out of older initialize results. Older clients still reach the skill
    as resources and through the pointer in the server instructions."""
    caps = modern(live, "server/discover")["result"]["capabilities"]
    assert "io.modelcontextprotocol/skills" in caps["extensions"] and "resources" in caps
    assert modern(live, "skills/list")["result"]["skills"][0]["uri"] == SKILL_URI
    init = post(live, INIT).json()["result"]
    assert SKILL_URI in init["instructions"]


def test_skills_list_and_read_match(live):
    import hashlib

    post(live, INIT)
    skills = rpc(live, "skills/list")["result"]["skills"]
    assert [s["uri"] for s in skills] == [SKILL_URI]
    entry = skills[0]
    assert entry["frontmatter"]["name"] == "igel-ums" and entry["frontmatter"]["description"]
    main = next(r for r in entry["resources"] if r["uri"] == SKILL_URI)
    text = rpc(live, "resources/read", {"uri": SKILL_URI})["result"]["contents"][0]["text"]
    raw = text.encode("utf-8")
    assert len(raw) == main["size"]
    assert main["digest"] == "sha256:" + hashlib.sha256(raw).hexdigest()


def test_skills_get(live):
    post(live, INIT)
    assert rpc(live, "skills/get", {"uri": SKILL_URI})["result"]["skill"]["uri"] == SKILL_URI
    err = rpc(live, "skills/get", {"uri": "skill://other/SKILL.md"})["error"]
    assert err["code"] == -32602


def test_skill_listed_as_resource(live):
    post(live, INIT)
    res = {r["uri"]: r for r in rpc(live, "resources/list")["result"]["resources"]}
    assert res[SKILL_URI]["mimeType"] == "text/markdown" and res[SKILL_URI]["name"] == "igel-ums"


def test_frontmatter_matches_file():
    from pathlib import Path

    from igel_mcp.skills import SkillsExtension, parse_frontmatter, skill_dir

    text = (skill_dir() / "SKILL.md").read_text("utf-8")
    assert SkillsExtension().entry()["frontmatter"] == parse_frontmatter(text)


@pytest.mark.parametrize("fm", ["---\nname: x\n---\n", "---\nname: x\ndescription: y\nlist:\n  - a\n---\n",
                                "---\nname: x\ndescription: [a]\n---\n", "no frontmatter"])
def test_frontmatter_rejects_unsupported(fm):
    from igel_mcp.skills import parse_frontmatter

    with pytest.raises(ValueError):
        parse_frontmatter(fm)



# -- permission-bound (imi) clients ---------------------------------------------

def _ums_header(user="mcp-restricted", password="secret"):
    import base64

    return "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()


def imi_post(url, body, ums=True):
    headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json",
               "Authorization": f"Bearer {IMI_TOKEN}"}
    if ums:
        headers["IGEL-UMS-Authorization"] = _ums_header()
    return httpx.post(url, json=body, headers=headers, timeout=10)


def test_imi_entry_and_parse():
    assert IMI_ENTRY.endswith(":imi")
    client = parse_tokens(IMI_ENTRY)[token_hash(IMI_TOKEN)]
    assert (client.name, client.mode) == ("restricted", "imi")


def test_imi_client_needs_ums_account(live):
    r = imi_post(live, INIT, ums=False)
    assert r.status_code == 401 and "permission-bound" in r.json()["error_description"]


def test_imi_client_sees_no_database_tools(live):
    assert imi_post(live, INIT).status_code == 200
    r = imi_post(live, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = {t["name"] for t in r.json()["result"]["tools"]}
    assert names and all(n.startswith("imi_") for n in names)
    full = post(live, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert any(t["name"].startswith("ums_") for t in full.json()["result"]["tools"])


def test_imi_client_cannot_call_database_tools(live):
    r = imi_post(live, {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                        "params": {"name": "db_query", "arguments": {"sql": "SELECT 1"}}})
    res = r.json()["result"]
    assert res["isError"] and "permission-bound" in res["content"][0]["text"]


def test_imi_client_runs_under_its_own_account(live, monkeypatch):
    import igel_mcp.server as s

    seen = []

    def fake(user, password):
        seen.append((user, password))
        raise s.ToolError("stop here")

    monkeypatch.setattr(s, "_imi_for_account", fake)
    r = imi_post(live, {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                        "params": {"name": "imi_list_devices", "arguments": {}}})
    assert r.json()["result"]["isError"] and seen == [("mcp-restricted", "secret")]


def test_ums_password_never_logged(live, caplog):
    caplog.set_level(logging.INFO)
    imi_post(live, INIT, ums=False)
    imi_post(live, {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                    "params": {"name": "db_query", "arguments": {"sql": "SELECT 1"}}})
    assert "secret" not in caplog.text and _ums_header() not in caplog.text


def test_bridge_sends_ums_account():
    b = Bridge("https://x.example/mcp", TOKEN, ums_account=("anna", "pw:with:colons"))
    import base64

    value = b.client.headers["IGEL-UMS-Authorization"]
    assert base64.b64decode(value[6:]).decode() == "anna:pw:with:colons"
    assert "IGEL-UMS-Authorization" not in Bridge("https://x.example/mcp", TOKEN).client.headers


def test_imi_token_needs_imi_url(monkeypatch):
    monkeypatch.setenv("IGEL_MCP_HTTP_TOKENS", IMI_ENTRY)
    with pytest.raises(ConfigError, match="IGEL_MCP_IMI_URL"):
        load_http_config()


def test_frontmatter_with_windows_line_endings():
    from igel_mcp.skills import parse_frontmatter

    fm = parse_frontmatter('---\r\nname: "x"\r\ndescription: "y z"\r\n---\r\n# body\r\n')
    assert fm == {"name": "x", "description": "y z"}


def test_server_mode_is_recognised_without_a_token(live):
    from igel_mcp import serversetup as ss

    class Reply:
        status_code = 401
        headers = {"www-authenticate": 'Bearer realm="igel-mcp"'}

    import httpx
    real = httpx.get
    seen = []

    def fake(url, **kw):
        seen.append((url, kw.get("verify")))
        return Reply()
    httpx.get = fake
    try:
        assert ss.runs_server_mode("ums01\\\\INSTANCE") is True
        assert seen == [("https://ums01:8765/mcp", False)]
        Reply.headers = {}
        assert ss.runs_server_mode("ums01") is False            # some other web server
        assert ss.runs_server_mode("") is False
    finally:
        httpx.get = real
    # the real gate answers a request without a token exactly like that
    r = httpx.get(live, timeout=5)
    assert r.status_code == 401 and "igel-mcp" in r.headers["www-authenticate"]
