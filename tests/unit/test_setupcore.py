"""Setup wizard logic without the window."""

import json
import os
import shutil
import socket
import ssl
import subprocess
import threading

import pytest

from igel_mcp import credstore as cs
from igel_mcp import setupcore as sc


def test_settings_roundtrip_refuses_secrets(tmp_path):
    p = tmp_path / "igel-mcp.env"
    sc.write_settings(p, {"IGEL_MCP_DB_TYPE": "mssql", "IGEL_MCP_DB_HOST": "sql01", "IGEL_MCP_DB_PORT": ""})
    assert sc.read_settings(p) == {"IGEL_MCP_DB_TYPE": "mssql", "IGEL_MCP_DB_HOST": "sql01"}
    assert p.read_text("utf-8").startswith("# igel-mcp settings")
    with pytest.raises(ValueError):
        sc.write_settings(p, {"IGEL_MCP_DB_PASSWORD": "x"})


def test_temp_environ_restores(monkeypatch):
    monkeypatch.setenv("IGEL_MCP_DB_HOST", "before")
    monkeypatch.delenv("IGEL_MCP_DB_PASSWORD", raising=False)
    with sc.temp_environ({"IGEL_MCP_DB_HOST": "inside"}, {"IGEL_MCP_DB_PASSWORD": "pw"}):
        assert os.environ["IGEL_MCP_DB_HOST"] == "inside"
        assert os.environ[cs.STORE_ENV] == "none"
    assert os.environ["IGEL_MCP_DB_HOST"] == "before" and "IGEL_MCP_DB_PASSWORD" not in os.environ


def test_register_claude_merges_and_backs_up(tmp_path):
    cfg = tmp_path / "claude_desktop_config.json"
    cfg.write_text(json.dumps({"mcpServers": {"other": {"command": "x"}}, "theme": "dark"}), "utf-8")
    backup = sc.register_claude(cfg, r"C:\Program Files\igel-mcp\igel-mcp.exe", tmp_path / "s.env")
    data = json.loads(cfg.read_text("utf-8"))
    assert data["theme"] == "dark" and "other" in data["mcpServers"]
    assert data["mcpServers"]["igel"]["args"] == ["--env-file", str(tmp_path / "s.env")]
    assert backup and backup.is_file()


def test_register_claude_leaves_broken_json_alone(tmp_path):
    cfg = tmp_path / "claude_desktop_config.json"
    cfg.write_text('{"mcpServers": {', "utf-8")
    with pytest.raises(ValueError):
        sc.register_claude(cfg, "igel-mcp", tmp_path / "s.env")
    assert cfg.read_text("utf-8") == '{"mcpServers": {'


def test_register_claude_creates_new_file(tmp_path):
    cfg = tmp_path / "Claude" / "claude_desktop_config.json"
    cfg.parent.mkdir()                                    # Claude Desktop made its folder, the file is new
    assert sc.register_claude(cfg, "igel-mcp", tmp_path / "s.env") is None
    assert "igel" in json.loads(cfg.read_text("utf-8"))["mcpServers"]


def test_generated_password_meets_policy():
    for _ in range(50):
        pw = sc.generate_password()
        assert len(pw) == 28 and not set(pw) & set("'\";{}=")
        assert any(c.islower() for c in pw) and any(c.isupper() for c in pw) and any(c.isdigit() for c in pw)


def test_mssql_batches_fill_names_and_password():
    batches = sc.mssql_batches("umsdb", "rmlogin", "Abc123-xyz")
    joined = "\n".join(batches)
    assert "<" not in joined.replace("<>", "") and "N'Abc123-xyz'" in joined
    assert "USE [master]" in batches[0] and joined.count("DENY SELECT") == 34
    with pytest.raises(ValueError):
        sc.mssql_batches("umsdb", "rmlogin", "bad'pw")


def test_mssql_batches_for_a_login_of_its_own():
    joined = "\n".join(sc.mssql_batches("umsdb", "rmlogin", "Abc123-xyz", "mcp_reader_pc01"))
    assert "CREATE LOGIN [mcp_reader_pc01]" in joined and "CREATE USER [mcp_reader_pc01] FOR LOGIN [mcp_reader_pc01]" in joined
    assert joined.count("TO [mcp_reader_pc01]") == 34 and "[mcp_reader]" not in joined


def test_login_name_per_computer():
    assert sc.login_name("NUC01") == "mcp_reader_nuc01"
    assert sc.login_name("ums-01.corp.example") == "mcp_reader_ums_01"
    assert sc.login_name("Büro PC#7") == "mcp_reader_büro_pc_7"
    assert sc.login_name("") == "mcp_reader" and sc.login_name("---") == "mcp_reader"
    assert len(sc.login_name("x" * 200)) == 63
    assert sc.login_name().startswith("mcp_reader")


def test_apply_writes_settings_secrets_and_claude(tmp_path):
    store = cs.MemoryStore()
    done = sc.apply({"IGEL_MCP_DB_TYPE": "mssql"}, {"IGEL_MCP_DB_PASSWORD": "pw", "IGEL_MCP_IMI_PASSWORD": ""},
                    tmp_path / "s.env", store, {"claude": tmp_path / "claude.json"})
    assert store.get("IGEL_MCP_DB_PASSWORD") == "pw" and store.keys() == ["IGEL_MCP_DB_PASSWORD"]
    assert "pw" not in (tmp_path / "s.env").read_text("utf-8") and len(done) == 3


@pytest.fixture
def tls_server(tmp_path):
    if not shutil.which("openssl"):
        pytest.skip("openssl needed to make a test certificate")
    key, crt = tmp_path / "k.pem", tmp_path / "c.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(key),
                    "-out", str(crt), "-days", "2", "-subj", "/CN=localhost",
                    "-addext", "subjectAltName=DNS:localhost"], check=True, capture_output=True)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(crt, key)
    srv = socket.create_server(("127.0.0.1", 0))
    port = srv.getsockname()[1]
    stop = threading.Event()

    def serve():
        srv.settimeout(0.2)
        while not stop.is_set():
            try:
                conn, _ = srv.accept()
            except OSError:
                continue
            try:
                with ctx.wrap_socket(conn, server_side=True):
                    pass
            except (ssl.SSLError, OSError):
                pass

    t = threading.Thread(target=serve, daemon=True)
    t.start()
    yield port, crt
    stop.set()
    t.join(2)
    srv.close()


def test_fetch_and_trust_certificate(tls_server, tmp_path):
    port, crt = tls_server
    info = sc.fetch_certificate(f"https://localhost:{port}")
    assert not info.trusted_already and "CN=localhost" in info.subject and len(info.sha256) == 64
    saved = sc.save_certificate(info.pem, tmp_path / "s.env")
    ctx = ssl.create_default_context(cafile=str(saved))
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
    with socket.create_connection(("localhost", port), timeout=5) as raw:
        with ctx.wrap_socket(raw, server_hostname="localhost") as tls:
            assert tls.version()


def test_certificate_names_are_compared_with_the_address(tls_server):
    port, _ = tls_server
    good = sc.fetch_certificate(f"https://localhost:{port}")
    assert good.name_ok and good.names == ("localhost",)
    wrong = sc.fetch_certificate(f"https://127.0.0.1:{port}")    # not in the certificate
    assert not wrong.name_ok and wrong.names == ("localhost",)


def test_host_matching_with_wildcards():
    assert sc._host_matches("ums.example.local", ("*.example.local",))
    assert not sc._host_matches("a.ums.example.local", ("*.example.local",))
    assert not sc._host_matches("localhost", ("ums01.example.local", "10.1.0.41"))
    assert sc._host_matches("10.1.0.41", ("ums01.example.local", "10.1.0.41"))


def test_apply_refuses_a_claude_folder_that_does_not_exist_before_anything_is_written(tmp_path):
    store = cs.MemoryStore()
    missing = tmp_path / "Packages" / "Claude_x" / "LocalCache" / "Roaming" / "Claude" / "claude_desktop_config.json"
    with pytest.raises(ValueError, match="Start Claude Desktop once"):
        sc.apply({"IGEL_MCP_DB_TYPE": "mssql"}, {"IGEL_MCP_DB_PASSWORD": "pw"}, tmp_path / "s.env", store,
                 {"claude": missing})
    assert not (tmp_path / "s.env").exists() and store.keys() == [] and not (tmp_path / "Packages").exists()


def test_apply_writes_claude_into_every_live_place(tmp_path, monkeypatch):
    extra = tmp_path / "Claude-Data" / "claude_x" / "claude_desktop_config.json"
    extra.parent.mkdir(parents=True)
    chosen = tmp_path / "claude.json"
    monkeypatch.setattr(sc.aiclients, "claude_targets", lambda: [extra, chosen])
    done = sc.apply({"IGEL_MCP_DB_TYPE": "mssql"}, {}, tmp_path / "s.env", cs.MemoryStore(), {"claude": chosen})
    assert "igel" in chosen.read_text("utf-8") and "igel" in extra.read_text("utf-8")
    assert sum("Claude Desktop" in line for line in done) == 2
