"""Tables and columns outside the known UMS schema are refused or hidden."""

import json

import pytest
import sqlglot

import igel_mcp.server as s
from igel_mcp import allowlist
from igel_mcp.db.base import QueryResult
from igel_mcp.guard import QueryRejected
from igel_mcp.masking import SECRET_COLUMNS
from igel_mcp.schema_inventory import TABLES, VERSION


def check(sql, dialect="postgres"):
    return allowlist.check(sqlglot.parse_one(sql, read=None if dialect == "derby" else dialect))


def test_inventory_shape():
    assert VERSION == "12.15" and len(TABLES) > 300
    assert "tcname" in TABLES["thinclient"] and "v_logmsg" in TABLES
    assert all(t == t.lower() and all(c == c.lower() for c in cols) for t, cols in TABLES.items())
    # every secret column is a known column, the two lists describe the same schema
    assert all(s.split(".")[1] in TABLES[s.split(".")[0]] for s in SECRET_COLUMNS)


@pytest.mark.parametrize("sql", [
    "SELECT tcname, unit_id FROM thinclient",
    "SELECT t.tcname AS name, f.version FROM rmlogin.thinclient t JOIN firmware f ON f.firmwareid = t.firmwareid",
    "SELECT count(*) AS n FROM thinclient GROUP BY firmwareid HAVING count(*) > 1 ORDER BY n",
    "SELECT x.name FROM (SELECT tcname AS name FROM thinclient) x WHERE x.name LIKE 'tc%'",
    "WITH d AS (SELECT dirid, name FROM directories) SELECT d.name FROM d",
    'SELECT "TCNAME" FROM "THINCLIENT"',
    "SELECT COUNT(*) FROM certificate",
    "SELECT 1 AS one",
    "SELECT tcname FROM thinclient WHERE tcid IN (SELECT tcid FROM thinclientsettings)",
])
def test_known_tables_and_columns_pass(sql):
    assert check(sql) is None


def test_star_returns_the_names_a_result_may_show():
    allowed = check("SELECT *, 1 AS extra FROM firmware")
    assert set(TABLES["firmware"]) <= allowed and "extra" in allowed and "tcname" not in allowed
    assert "tcname" in check("SELECT t.* FROM thinclient t")


@pytest.mark.parametrize("sql, text", [
    ("SELECT a FROM brand_new_table", "table 'brand_new_table' is not part"),
    ("SELECT * FROM rmlogin.new_in_12_16", "new_in_12_16"),
    ("SELECT tcname FROM thinclient t JOIN new_secrets n ON n.tcid = t.tcid", "new_secrets"),
    ("SELECT new_token FROM thinclient", "column 'new_token' is not known in thinclient"),
    ("SELECT t.tcname, t.shiny_new FROM thinclient t", "shiny_new"),
    ("SELECT tcname FROM thinclient WHERE recovery_blob IS NOT NULL", "recovery_blob"),
    ("SELECT tcname FROM thinclient ORDER BY something_else", "something_else"),
    ("SELECT thinclient FROM thinclient", "column 'thinclient'"),
    ("SELECT t::text FROM thinclient t", "column 't'"),
    ("SELECT row_to_json(t.*) FROM thinclient t", "star inside a function"),
    ("SELECT to_jsonb(t.*) AS j FROM firmware t", "star inside a function"),
    ("SELECT a FROM (SELECT * FROM firmware) AS x(a, b, c, d, e)", "column list on a table alias"),
    ("SELECT version, modelname FROM firmware UNION ALL SELECT * FROM firmware", "UNION"),
    ("SELECT t.tcname FROM thinclient t, pg_class c", "system catalogs"),
    ("SELECT tcname FROM thinclient, information_schema.tables", "system catalogs"),
])
def test_refused(sql, text):
    with pytest.raises(QueryRejected, match=text):
        check(sql)


@pytest.mark.parametrize("sql", [
    "SELECT relname FROM pg_class",
    "SELECT table_name FROM information_schema.tables",
    "SELECT name FROM sys.tables",
    "SELECT 1 FROM SYSIBM.SYSDUMMY1",
])
def test_system_catalogs_alone_are_left_to_the_guard(sql):
    assert check(sql) is None


def test_legacy_table_of_derby_and_sql_server_is_known():
    assert allowlist.is_known_table("RMSEQUENCES") and "rmsequences" not in TABLES
    assert check("SELECT * FROM rmsequences") == {"seqname", "currval", "step"}
    assert check("SELECT seqname, currval FROM rmsequences") is None


def test_hide_unknown():
    cols = ["firmwareid", "version", "new_license_blob", "other"]
    rows = [[1, "12.10", "SECRET", None], [2, "12.11", "SECRET2", "x"]]
    hidden = allowlist.hide_unknown(cols, rows, {"firmwareid", "version"})
    assert hidden == ["new_license_blob", "other"]
    assert rows == [[1, "12.10", allowlist.HIDDEN, None], [2, "12.11", allowlist.HIDDEN, allowlist.HIDDEN]]
    assert "new_license_blob, other" in allowlist.hidden_note(hidden)


class FakeBackend:
    CATALOG_ROWS = 100000
    dialect = "postgres"
    display_name = "Test DB"
    column_lock = True

    def __init__(self):
        self.ran = []

    def run(self, sql, params=None, *, max_rows=None, table=None, tables=None):
        self.ran.append(sql)
        return QueryResult(["firmwareid", "version", "new_license_blob"], [[1, "12.10.1", "SECRET"]])

    def sample_rows(self, table, limit):
        return QueryResult(["tcid", "tcname", "added_in_12_16"], [[1, "tc01", "SECRET"]])

    def describe_table(self, table):
        return {"table": table, "columns": [
            {"column_name": "tcid", "readable": True}, {"column_name": "added_in_12_16", "readable": True}]}

    def list_tables(self):
        return QueryResult(["table_name", "kind"], [["thinclient", "table"], ["new_in_12_16", "table"]])


@pytest.fixture
def b(monkeypatch):
    monkeypatch.setenv("IGEL_MCP_SCHEMA_CHECK", "warn")
    fake = FakeBackend()
    monkeypatch.setattr(s, "backend", lambda: fake)
    return fake


def test_query_hides_new_columns_behind_a_star(b):
    out = s.db_query("SELECT * FROM firmware")
    assert out["rows"] == [{"firmwareid": 1, "version": "12.10.1", "new_license_blob": allowlist.HIDDEN}]
    assert "new_license_blob" in out["notes"][0] and "SECRET" not in json.dumps(out)


def test_query_without_a_star_is_not_touched(b):
    # an unnamed expression has a result name that is no column, it must stay visible
    b.run = lambda sql, params=None, **kw: QueryResult(["count"], [[3]])
    assert s.db_query("SELECT count(*) FROM thinclient")["rows"] == [{"count": 3}]


def test_query_on_an_unknown_table_never_reaches_the_database(b):
    with pytest.raises(Exception, match="not part of the UMS schema"):
        s.db_query("SELECT * FROM new_in_12_16")
    with pytest.raises(Exception, match="column 'added_in_12_16' is not known"):
        s.db_query("SELECT added_in_12_16 FROM thinclient")
    assert b.ran == []


def test_sample_rows(b):
    out = s.db_sample_rows("thinclient")
    assert out["rows"] == [{"tcid": 1, "tcname": "tc01", "added_in_12_16": allowlist.HIDDEN}]
    with pytest.raises(Exception, match="not part of the UMS schema"):
        s.db_sample_rows("new_in_12_16")


def test_describe_marks_unknown_columns(b):
    cols = {c["column_name"]: c for c in s.db_describe_table("thinclient")["columns"]}
    assert cols["tcid"]["readable"] is True and "known" not in cols["tcid"]
    assert cols["added_in_12_16"] == {"column_name": "added_in_12_16", "readable": False, "known": False}
    assert "cannot be read" in s.db_describe_table("new_in_12_16")["notes"][0]


def test_list_tables_names_the_unknown_ones(b):
    out = s.db_list_tables()
    assert len(out["rows"]) == 2 and "1 table(s)" in out["notes"][0] and "new_in_12_16" in out["notes"][0]


def test_off_switches_the_allowlist_off(b, monkeypatch):
    monkeypatch.setenv("IGEL_MCP_SCHEMA_CHECK", "off")
    assert s.db_query("SELECT * FROM new_in_12_16")["rows"][0]["new_license_blob"] == "SECRET"
    assert s.db_sample_rows("new_in_12_16")["rows"][0]["added_in_12_16"] == "SECRET"
    assert "notes" not in s.db_list_tables()
