"""Tests of the packaged igel-mcp.exe, set IGEL_MCP_EXE to its path.

They prove that the build carries everything that loads on demand: the
database drivers, the sqlglot dialects, server mode, the skill and the schema
map. No database is needed, the drivers only have to load and fail cleanly.
"""

import json
import os
import socket
import subprocess
import time

import pytest

EXE = os.environ.get("IGEL_MCP_EXE", "")
pytestmark = pytest.mark.skipif(not EXE, reason="set IGEL_MCP_EXE to the built igel-mcp.exe")

INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "exe-test", "version": "1"}}}
INITIALIZED = {"jsonrpc": "2.0", "method": "notifications/initialized"}


def clean_env(**extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith("IGEL_MCP_")}
    env.update(extra)
    return env


def talk(args, messages, env, timeout=60):
    """Send JSON-RPC lines to the exe on stdin and keep it open until every
    request has its answer (closing stdin early ends the session), return the
    answers by id."""
    import queue
    import threading

    p = subprocess.Popen([EXE, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, env=env)
    lines: "queue.Queue[str]" = queue.Queue()
    threading.Thread(target=lambda: [lines.put(l) for l in p.stdout], daemon=True).start()
    wanted = {m["id"] for m in messages if "id" in m}
    answers = {}
    for m in messages:
        p.stdin.write(json.dumps(m) + "\n")
        p.stdin.flush()
    deadline = time.time() + timeout
    while wanted - answers.keys() and time.time() < deadline:
        try:
            msg = json.loads(lines.get(timeout=1))
        except (queue.Empty, ValueError):
            continue
        if "id" in msg:
            answers[msg["id"]] = msg
    p.stdin.close()
    try:
        p.wait(15)
    except subprocess.TimeoutExpired:
        p.kill()
    p.stderr_text = p.stderr.read() if p.stderr else ""
    p.stderr = None
    return answers, p


def call(i, name, **args):
    return {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": name, "arguments": args}}


def text(answer):
    return answer["result"]["content"][0]["text"]


def test_version():
    out = subprocess.run([EXE, "--version"], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0 and out.stdout.strip()


@pytest.mark.parametrize("db_type, expect", [
    ("postgres", "cannot connect to the UMS database"),
    ("mssql", "SQL Server"),
    ("derby", "JVM"),
])
def test_database_drivers_load(db_type, expect):
    env = clean_env(IGEL_MCP_DB_TYPE=db_type, IGEL_MCP_DB_HOST="127.0.0.1", IGEL_MCP_DB_PORT="9",
                    IGEL_MCP_DB_NAME="x", IGEL_MCP_DB_USER="x", IGEL_MCP_DB_PASSWORD="x",
                    IGEL_MCP_JAVA_HOME="C:\\no-java-here")
    answers, p = talk([], [INIT, INITIALIZED, call(2, "ums_summary"),
                           call(3, "db_query", sql="DELETE FROM thinclient")], env)
    assert expect in text(answers[2]), (text(answers[2]), p.stderr_text[-500:])
    assert "only SELECT" in text(answers[3])       # the guard and the dialect are in the build


def test_token_new():
    out = subprocess.run([EXE, "token", "new", "exe-test"], capture_output=True, text=True, timeout=60)
    assert "IGEL_MCP_CONNECT_TOKEN=igmcp_" in out.stdout and "exe-test:" in out.stdout


def test_server_mode_with_connect():
    out = subprocess.run([EXE, "token", "new", "exe-test"], capture_output=True, text=True, timeout=60).stdout
    token = next(l.split("=", 1)[1] for l in out.splitlines() if "IGEL_MCP_CONNECT_TOKEN=" in l)
    entry = out.strip().splitlines()[-1].strip()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = subprocess.Popen([EXE, "serve"], env=clean_env(IGEL_MCP_HTTP_TOKENS=entry, IGEL_MCP_HTTP_PORT=str(port)),
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    try:
        for _ in range(120):
            with socket.socket() as s:
                if s.connect_ex(("127.0.0.1", port)) == 0:
                    break
            time.sleep(0.5)
        answers, p = talk(["connect", f"http://127.0.0.1:{port}/mcp"],
                          [INIT, INITIALIZED, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                           {"jsonrpc": "2.0", "id": 3, "method": "skills/list"},
                           {"jsonrpc": "2.0", "id": 4, "method": "resources/read",
                            "params": {"uri": "igel://schema-map"}}],
                          clean_env(IGEL_MCP_CONNECT_TOKEN=token))
        assert answers[1]["result"]["serverInfo"]["name"] == "igel-mcp", p.stderr_text[-500:]
        assert any(t["name"] == "ums_summary" for t in answers[2]["result"]["tools"])
        assert answers[3]["result"]["skills"][0]["uri"] == "skill://igel-ums/SKILL.md"
        assert "UMS database schema map" in answers[4]["result"]["contents"][0]["text"]
    finally:
        server.terminate()
        server.wait(10)


def test_setup_sql_is_packaged():
    out = subprocess.run([EXE, "sql", "mssql", "--database", "umsdb", "--schema", "rmlogin"],
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0 and "USE [umsdb]" in out.stdout


def test_secret_in_credential_manager():
    key = "IGEL_MCP_CONNECT_UMS_PASSWORD"
    run = lambda *a, **kw: subprocess.run([EXE, "secret", *a], capture_output=True, text=True,
                                          timeout=60, env=clean_env(), **kw)
    stored = run("set", key, "--stdin", input="exe-test-secret\n")
    assert stored.returncode == 0, stored.stderr
    try:
        listed = run("list")
        assert key in listed.stdout and "exe-test-secret" not in listed.stdout + listed.stderr
    finally:
        assert run("delete", key).returncode == 0


def test_setup_wizard_exe_is_built():
    from pathlib import Path

    assert (Path(EXE).parent / "igel-mcp-configure.exe").is_file()


@pytest.mark.parametrize("name", ["igel-mcp.exe", "igel-mcp-configure.exe"])
def test_exes_carry_the_version_resource(name):
    """Code signing through SignPath Foundation needs the product name to be
    the project name and one product version for the whole build."""
    path = os.path.join(os.path.dirname(EXE), name)
    ps = ("$v = (Get-Item -LiteralPath $env:EXE_UNDER_TEST).VersionInfo; "
          "Write-Output ($v.ProductName + '|' + $v.ProductVersion + '|' + $v.OriginalFilename)")
    out = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps],
                         capture_output=True, text=True, env={**os.environ, "EXE_UNDER_TEST": path},
                         timeout=60).stdout.strip()
    product, version, original = out.split("|")
    expected = subprocess.run([EXE, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    assert (product, version, original) == ("igel-mcp", expected, name)


def test_third_party_notices_are_in_the_package():
    from pathlib import Path

    notices = (Path(EXE).parent / "THIRD-PARTY-NOTICES.txt").read_text("utf-8", errors="replace")
    for name in ("Python Software Foundation", "Fluent UI", "httpx", "cryptography", "pywebview", "mcp",
                 "psycopg", "Lesser General Public License", "sqlglot", "pyodbc", "JPype1", "WiX Toolset"):
        assert name in notices, name
    # setup.exe and the MSI contain WiX parts, their license text has to come along
    wix = (Path(EXE).parent / "WIX-LICENSE.txt").read_text("utf-8", errors="replace")
    assert "Microsoft Reciprocal License" in wix
