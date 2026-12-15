"""Permission-bound clients against the Linux lab UMS.

Needs the IMI settings plus IGEL_MCP_RESTRICTED_USER / _PASSWORD: a UMS admin
with Browse on Lab, Browse and Read on Lab/Test and Read on the profile
Test-Tie-1 only (lab build guide, section on UMS permissions). Server mode runs
on loopback, the bridge sends the restricted account."""

import io
import json
import os
import socket
import threading
import time

import pytest

pytestmark = pytest.mark.lab


@pytest.fixture(scope="module")
def server_url():
    if not (os.environ.get("IGEL_MCP_IMI_URL") and os.environ.get("IGEL_MCP_RESTRICTED_USER")):
        pytest.skip("needs the IMI and IGEL_MCP_RESTRICTED_USER/_PASSWORD")
    import uvicorn

    from igel_mcp.serve import HttpConfig, build_app
    from igel_mcp.tokens import new_token, parse_tokens

    full_token, full_entry = new_token("lab-full")
    imi_token, imi_entry = new_token("lab-restricted", "imi")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    cfg = HttpConfig(host="127.0.0.1", port=port, cert="", key="", names=("127.0.0.1",),
                     tokens=parse_tokens(full_entry + "," + imi_entry), log_file="")
    srv = uvicorn.Server(uvicorn.Config(build_app(cfg), host="127.0.0.1", port=port,
                                        log_config=None, log_level="warning", lifespan="on"))
    threading.Thread(target=srv.run, daemon=True).start()
    for _ in range(100):
        if srv.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}/mcp", full_token, imi_token
    srv.should_exit = True


def call(url, token, tool, account=None, **args):
    from igel_mcp.connect import Bridge

    out = io.BytesIO()
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                        "clientInfo": {"name": "lab", "version": "1"}}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": args}}]
    b = Bridge(url, token, out=out, ums_account=account)
    for m in msgs:
        b.handle(json.dumps(m))
    answer = [json.loads(line) for line in out.getvalue().decode().splitlines()][-1]
    res = answer["result"]
    return res.get("isError", False), json.loads(res["content"][0]["text"]) if not res.get("isError") \
        else res["content"][0]["text"]


def restricted():
    return os.environ["IGEL_MCP_RESTRICTED_USER"], os.environ["IGEL_MCP_RESTRICTED_PASSWORD"]


def test_restricted_admin_sees_only_its_devices(server_url):
    url, _, imi_token = server_url
    err, out = call(url, imi_token, "imi_list_devices", restricted())
    assert not err and sorted(r["name"] for r in out["rows"]) == ["tc02"]


def test_restricted_admin_sees_only_its_profile(server_url):
    url, _, imi_token = server_url
    err, out = call(url, imi_token, "imi_list_profiles", restricted())
    assert not err and [r["name"] for r in out["rows"]] == ["Test-Tie-1"]


def test_restricted_admin_cannot_use_the_database(server_url):
    url, _, imi_token = server_url
    err, text = call(url, imi_token, "ums_list_devices", restricted())
    assert err and "permission-bound" in text


def test_full_client_sees_everything(server_url):
    url, full_token, _ = server_url
    err, out = call(url, full_token, "imi_list_devices")
    assert not err and {"tc01", "tc02"} <= {r["name"] for r in out["rows"]}


def test_wrong_ums_password_is_refused(server_url):
    url, _, imi_token = server_url
    err, text = call(url, imi_token, "imi_list_devices", (restricted()[0], "wrong-password"))
    assert err and "login refused" in text and "IGEL_MCP_CONNECT_UMS_USER" in text
