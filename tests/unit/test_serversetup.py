"""Server mode set up by the wizard: the parts that run without Windows."""

import subprocess

import pytest

from igel_mcp import serversetup as ss

DB_LIST = """ACTIVE DATABASE HOST      USER    DB-TYPE     ID
false  rmdb     localhost rmlogin Embedded DB  1
true   umsdb    localhost rmlogin SQL Server   2
"""
SHOW_MSSQL = """ID:              2
Active:          true
DB type:         SQL Server
Host:            localhost
Domain:
Port:            1433
User:            rmlogin
Schema:          RMLOGIN
Database/SID:    umsdb
Instance:
JDBC parameters: sendStringParametersAsUnicode=false;trustServerCertificate=true;
"""
SHOW_DERBY = SHOW_MSSQL.replace("SQL Server", "Embedded DB").replace("1433", "1528").replace(
    "umsdb", "rmdb").replace("RMLOGIN", "rmlogin").replace("sendStringParametersAsUnicode=false;trustServerCertificate=true;", "")


def test_db_list_and_show_as_printed_by_ums_12_15():
    rows = ss.parse_db_list(DB_LIST)
    assert [(r["active"], r["type"], r["id"]) for r in rows] == [("false", "Embedded DB", "1"), ("true", "SQL Server", "2")]
    assert ss.datasource_values(ss.parse_db_show(SHOW_MSSQL)) == {
        "IGEL_MCP_DB_TYPE": "mssql", "IGEL_MCP_DB_HOST": "localhost", "IGEL_MCP_DB_PORT": "1433",
        "IGEL_MCP_DB_NAME": "umsdb", "IGEL_MCP_DB_SCHEMA": "rmlogin", "IGEL_MCP_DB_TRUST_SERVER_CERT": "true"}
    derby = ss.datasource_values(ss.parse_db_show(SHOW_DERBY))
    assert derby["IGEL_MCP_DB_TYPE"] == "derby" and derby["IGEL_MCP_DB_PORT"] == ""


def test_named_instance_and_unsupported_type():
    show = ss.parse_db_show(SHOW_MSSQL.replace("Instance:", "Instance:        SQLEXPRESS"))
    assert ss.datasource_values(show)["IGEL_MCP_DB_HOST"] == "localhost\\SQLEXPRESS"
    with pytest.raises(ValueError, match="not supported"):
        ss.datasource_values(ss.parse_db_show(SHOW_MSSQL.replace("SQL Server", "Oracle")))


def test_active_datasource_runs_list_then_show(tmp_path):
    exe = tmp_path / "umsadmin-cli.exe"
    exe.write_text("")
    calls = []

    def run(args):
        calls.append(args[1:])
        out = DB_LIST if args[2] == "list" else SHOW_MSSQL
        return subprocess.CompletedProcess(args, 0, out, "")

    values = ss.active_datasource(run, exe)
    assert calls == [["db", "list"], ["db", "show", "-i", "2"]] and values["IGEL_MCP_DB_NAME"] == "umsdb"
    failed = ss.active_datasource(lambda a: subprocess.CompletedProcess(a, 1, "", "denied"), exe)
    assert isinstance(failed, ss.Result) and not failed.ok
    assert not ss.active_datasource(run, tmp_path / "missing.exe").ok


def test_derby_access_lists_keep_other_users():
    assert ss.derby_access_lists(None, None) == ("mcp_reader", "")
    assert ss.derby_access_lists("reporting, MCP_READER", "rmlogin,mcp_reader") == ("reporting,mcp_reader", "rmlogin")


class FakeDerby:
    def __init__(self, props):
        self.props, self.closed = props, False

    def createStatement(self):
        outer = self

        class St:
            def executeQuery(self, sql):
                name = sql.split("'")[1]

                class Rs:
                    done = False

                    def next(self):
                        r, Rs.done = not Rs.done, True
                        return r

                    def getString(self, i):
                        return outer.props.get(name)
                return Rs()

            def close(self):
                pass
        return St()

    def prepareStatement(self, sql):
        outer, args = self, {}

        class Ps:
            def setString(self, i, v):
                args[i] = v

            def execute(self):
                outer.props[args[1]] = args[2]

            def close(self):
                pass
        return Ps()

    def close(self):
        self.closed = True


def test_create_derby_reader_sets_user_and_read_only_list():
    db = FakeDerby({"derby.database.readOnlyAccessUsers": "reporting", "derby.database.fullAccessUsers": "rmlogin"})
    r = ss.create_derby_reader("rm-pw", "Abcdefghijkl1234", connect=lambda u, p: db)
    assert r.ok and db.closed
    assert db.props["derby.user.mcp_reader"] == "Abcdefghijkl1234"
    assert db.props["derby.database.readOnlyAccessUsers"] == "reporting,mcp_reader"
    assert db.props["derby.database.fullAccessUsers"] == "rmlogin"
    assert "rm-pw" not in r.message
    assert not ss.create_derby_reader("x", "short", connect=lambda u, p: db).ok


def test_self_signed_and_pfx_round_trip():
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.serialization import pkcs12

    cert_pem, key_pem = ss.self_signed(["ums01.example.local", "10.1.0.41"])
    info = ss.cert_info(cert_pem)
    assert info["names"][:1] == ["ums01.example.local"] and info["self_signed"]
    cert = x509.load_pem_x509_certificate(cert_pem)
    key = serialization.load_pem_private_key(key_pem, None)
    pfx = pkcs12.serialize_key_and_certificates(b"igel", key, cert, None,
                                                serialization.BestAvailableEncryption(b"pfx-pw"))
    chain, key2 = ss.load_pfx(pfx, "pfx-pw")
    assert chain.startswith(b"-----BEGIN CERTIFICATE") and b"PRIVATE KEY" in key2
    with pytest.raises(ValueError, match="wrong password"):
        ss.load_pfx(pfx, "nope")


def test_client_file_round_trip_and_checks():
    text = ss.client_file("https://ums01:8765/mcp", "igmcp_abc", "imi", "PEM", "pc-anna")
    data = ss.read_client_file(text)
    assert data["token"] == "igmcp_abc" and data["mode"] == "imi" and data["ca_pem"] == "PEM"
    for bad in ("{}", "not json", '{"kind": "igel-mcp client", "url": "http://x", "token": "igmcp_a"}'):
        with pytest.raises(ValueError):
            ss.read_client_file(bad)


def test_client_entries_show_no_hashes():
    raw = "pc1:" + "a" * 64 + ",helpdesk:" + "b" * 64 + ":imi"
    assert [(c["name"], c["mode"]) for c in ss.client_entries(raw)] == [("pc1", "full"), ("helpdesk", "imi")]


def test_remote_addresses_never_open_to_everyone():
    assert ss.parse_remote("10.1.0.16, 10.1.0.24 10.1.0.0/16") == ["10.1.0.16", "10.1.0.24", "10.1.0.0/16"]
    for bad in ("", "0.0.0.0/0", "any", "pc01"):
        with pytest.raises(ValueError):
            ss.parse_remote(bad)
    cmds = ss.firewall_commands(8765, ["10.1.0.16"])
    assert cmds[1][-3:] == ["localport=8765", "remoteip=10.1.0.16", "profile=any"]


def test_server_settings_refuse_secrets(tmp_path):
    with pytest.raises(ValueError):
        ss.write_server_settings({"IGEL_MCP_DB_PASSWORD": "x"}, tmp_path / "server.env")
    path = ss.write_server_settings({"IGEL_MCP_HTTP_PORT": "8765", "IGEL_MCP_DB_TYPE": "mssql"}, tmp_path / "server.env")
    assert "IGEL_MCP_HTTP_PORT=8765" in path.read_text("utf-8")


def test_server_values_listen_with_tls_and_drop_secrets():
    v = ss.server_values({"IGEL_MCP_DB_TYPE": "mssql", "IGEL_MCP_DB_PASSWORD": "x"}, {}, 8765,
                         ["ums01.example.local"], "pc1:" + "a" * 64)
    assert "IGEL_MCP_DB_PASSWORD" not in v and v["IGEL_MCP_HTTP_HOST"] == "0.0.0.0"
    assert v["IGEL_MCP_HTTP_NAMES"] == "ums01.example.local" and v["IGEL_MCP_HTTP_CERT"].endswith("server-cert.pem")


def test_apply_server_needs_a_client():
    with pytest.raises(ValueError, match="at least one client"):
        ss.apply_server({}, {}, {}, 8765, ["x"], "", None, None, ["10.0.0.1"])
