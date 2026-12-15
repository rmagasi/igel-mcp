"""SQL Server backend parts that run without a database."""

import pytest

from igel_mcp.config import ConfigError, DbConfig, load_db_config
from igel_mcp.db.mssql import (
    _message, _translate, bind_mssql, connection_string, like_pattern, type_text,
)
from igel_mcp.guard import QueryRejected, check_select


def cfg(**kw):
    base = dict(db_type="mssql", host="sql01", port=1433, name="umsdb", user="mcp_reader",
                password="p;w}d=1", schema="rmlogin", sslmode="prefer", max_rows=200,
                statement_timeout_ms=15000)
    base.update(kw)
    return DbConfig(**base)


def test_connection_string_sql_login_escapes_password():
    s = connection_string(cfg())
    assert "Driver={ODBC Driver 18 for SQL Server}" in s
    assert "Server=tcp:sql01,1433" in s
    assert "PWD={p;w}}d=1}" in s
    assert "ApplicationIntent=ReadOnly" in s and "Encrypt=yes" in s
    assert "TrustServerCertificate=no" in s and "Trusted_Connection" not in s


def test_connection_string_windows_auth_and_instance():
    s = connection_string(cfg(auth="windows", user="", password="", host=r"sql01\UMS",
                              trust_server_cert=True))
    assert "Trusted_Connection=yes" in s and "UID=" not in s and "PWD=" not in s
    assert r"Server=sql01\UMS;" in s and "TrustServerCertificate=yes" in s


def test_list_becomes_one_json_parameter():
    sql, args = bind_mssql("WHERE a IN (:ids) AND b = :x", {"ids": [3, 1], "x": "k"})
    assert sql == "WHERE a IN (SELECT value FROM OPENJSON(?)) AND b = ?"
    assert args == ["[3, 1]", "k"]


def test_empty_list_matches_nothing():
    sql, args = bind_mssql("WHERE a IN (:ids)", {"ids": []})
    assert args == ["[]"] and "OPENJSON" in sql


def test_many_values_stay_one_parameter():
    _, args = bind_mssql("c IN (:classes) OR d IN (:classes)", {"classes": [f"c{i}" for i in range(5000)]})
    assert len(args) == 2


def test_like_pattern_escapes_wildcards():
    assert like_pattern("unit_id") == "%unit[_]id%"
    assert like_pattern("50%[x]") == "%50[%][[]x]%"


def test_type_text():
    assert type_text({"type_name": "varchar", "max_length": 255, "precision": 0, "scale": 0}) == "varchar(255)"
    assert type_text({"type_name": "nvarchar", "max_length": -1, "precision": 0, "scale": 0}) == "nvarchar(max)"
    assert type_text({"type_name": "nvarchar", "max_length": 100, "precision": 0, "scale": 0}) == "nvarchar(50)"
    assert type_text({"type_name": "decimal", "max_length": 9, "precision": 19, "scale": 2}) == "decimal(19,2)"
    assert type_text({"type_name": "bit", "max_length": 1, "precision": 1, "scale": 0}) == "bit"


class FakeOdbcError(Exception):
    pass


def test_messages_lose_odbc_prefix_and_suffix():
    e = FakeOdbcError("42000", "[42000] [Microsoft][ODBC Driver 18 for SQL Server][SQL Server]The SELECT "
                      "permission was denied on the column 'EPR_LICENSE_ACTKEY' of the object "
                      "'EPR_UMS_LICENSE_FILES'. (230) (SQLExecDirectW)")
    assert _message(e).startswith("The SELECT permission was denied")
    assert "(230)" not in _message(e)
    assert "secret columns are locked" in str(_translate(e, 1000))


def test_write_denied_and_timeout():
    w = FakeOdbcError("42000", "[Microsoft][ODBC Driver 18 for SQL Server][SQL Server]The UPDATE "
                      "permission was denied on the object 'THINCLIENT'. (229) (SQLExecDirectW)")
    assert "write attempt blocked" in str(_translate(w, 1000))
    t = FakeOdbcError("HYT00", "[Microsoft][ODBC Driver 18 for SQL Server]Query timeout expired (0) (SQLExecDirectW)")
    assert "statement timeout" in str(_translate(t, 1000))


@pytest.mark.parametrize("sql", [
    "SELECT 1; WAITFOR DELAY '00:00:10'",
    "WAITFOR DELAY '00:00:10'",
    "SELECT * FROM sys.fn_get_audit_file('c:\\x', default, default)",
    "SELECT PWDCOMPARE('x', 0x01)",
    "DBCC CHECKDB",
    "SELECT tcname INTO #t FROM thinclient",
])
def test_tsql_rejected(sql):
    with pytest.raises(QueryRejected):
        check_select(sql, "tsql")


def test_tsql_select_with_top_passes():
    check_select("SELECT TOP (10) tcname, unit_id FROM thinclient ORDER BY tcname", "tsql")


@pytest.fixture
def env(monkeypatch):
    import os

    for key in list(os.environ):
        if key.startswith("IGEL_MCP_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("IGEL_MCP_DB_TYPE", "sqlserver")
    monkeypatch.setenv("IGEL_MCP_DB_HOST", "sql01")
    monkeypatch.setenv("IGEL_MCP_DB_NAME", "umsdb")
    return monkeypatch


def test_config_mssql_defaults(env):
    env.setenv("IGEL_MCP_DB_USER", "mcp_reader")
    env.setenv("IGEL_MCP_DB_PASSWORD", "x")
    c = load_db_config()
    assert (c.db_type, c.port, c.auth, c.encrypt, c.trust_server_cert) == ("mssql", 1433, "sql", "yes", False)


def test_config_windows_auth_needs_no_password(env):
    env.setenv("IGEL_MCP_DB_AUTH", "windows")
    env.setenv("IGEL_MCP_DB_TRUST_SERVER_CERT", "true")
    c = load_db_config()
    assert c.auth == "windows" and c.user == "" and c.trust_server_cert


def test_config_rejects_bad_encrypt(env):
    env.setenv("IGEL_MCP_DB_AUTH", "windows")
    env.setenv("IGEL_MCP_DB_ENCRYPT", "maybe")
    with pytest.raises(ConfigError, match="ENCRYPT"):
        load_db_config()


def test_config_windows_auth_only_for_mssql(env):
    env.setenv("IGEL_MCP_DB_TYPE", "postgres")
    env.setenv("IGEL_MCP_DB_AUTH", "windows")
    with pytest.raises(ConfigError, match="mssql only"):
        load_db_config()


def test_summary_override_drops_derby_dummy_table():
    from igel_mcp.db.mssql import MssqlBackend
    from igel_mcp.db.portable_queries import sql_for

    b = MssqlBackend(cfg())
    assert "SYSDUMMY1" not in sql_for(b, "summary_counts")
    assert "SELECT" in sql_for(b, "summary_counts")


@pytest.mark.parametrize("detail, expect", [
    ("Login failed for user 'mcp_reader'.", "IGEL_MCP_DB_PASSWORD"),
    ("SSL Provider: The certificate chain was issued by an authority that is not trusted.", "IGEL_MCP_DB_TRUST_SERVER_CERT"),
    ("Data source name not found and no default driver specified", "ODBC Driver 18"),
    ("TCP Provider: No such host is known.", "IGEL_MCP_DB_HOST"),
    ("TCP Provider: The wait operation timed out.", "firewalls"),
])
def test_connect_hints(detail, expect):
    from igel_mcp.db.mssql import connect_hint

    msg = connect_hint(detail, cfg())
    assert expect in msg and detail in msg


def test_postgres_connect_hints():
    from igel_mcp.db.postgres import connect_hint

    c = cfg(db_type="postgres", port=5432)
    base = 'connection failed: connection to server at "10.0.0.1", port 5432 failed: FATAL:  '
    msg = connect_hint(base + 'password authentication failed for user "mcp_reader"', c)
    assert "IGEL_MCP_DB_PASSWORD" in msg and "connection to server" not in msg
    assert "pg_hba.conf" in connect_hint(base + 'no pg_hba.conf entry for host "10.0.0.2"', c)
    assert "IGEL_MCP_DB_PORT" in connect_hint("connection timeout expired", c)


def test_check_output_name_has_no_model_hint():
    from igel_mcp.db.mssql import MssqlBackend

    assert MssqlBackend.product_name == "Microsoft SQL Server"
    assert "TOP n" in MssqlBackend.display_name
