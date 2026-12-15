"""Lab tests for the UMS database on Microsoft SQL Server, as mcp_reader."""

import pytest

from igel_mcp.db import DatabaseError
from igel_mcp.guard import check_select
from igel_mcp.masking import MASK

pytestmark = pytest.mark.lab


@pytest.fixture(autouse=True)
def _mssql_only(backend):
    if backend.dialect != "tsql":
        pytest.skip("SQL Server lab test")


UPDATE_NOTHING = "UPDATE thinclient SET tcname = tcname WHERE 1 = 0"  # changes no row


def test_summary(backend):
    rec = backend.known("ums_summary").as_records()[0]
    assert rec["schema_version"].startswith("12.")
    assert rec["devices"] >= 1 and rec["ums_servers"]


def test_every_known_query_runs(backend):
    from igel_mcp.db.portable_queries import QUERIES

    params = {"name": None, "state": None, "os_version": None, "key": "x", "tcid": -1,
              "dirid": -1, "recursive": True, "profileid": -1, "days": 30, "device": None,
              "user": None, "ids": [-1], "classes": ["x"], "pat": "%x%"}
    for name in QUERIES:
        backend.known(name, params)


def test_known_queries_on_a_real_device(backend):
    tcid = backend.known("find_device", {"key": backend.known("list_devices", {
        "name": None, "state": None, "os_version": None}).as_records()[0]["name"]}).rows[0][0]
    p = {"tcid": tcid}
    assert backend.known("device_core", p).rows
    backend.known("device_licenses", p)
    backend.known("effective_assignments", p)
    dirs = backend.known("ums_summary").as_records()[0]["device_directories"]
    assert len(backend.known("directory_tree").rows) == dirs


def test_list_parameter_with_thousands_of_values(backend):
    classes = [r["classname"] for r in backend.run("SELECT classname FROM pclass",
                                                   max_rows=backend.CATALOG_ROWS).as_records()]
    assert len(classes) > 2100  # more than SQL Server takes as separate parameters
    backend.known("effective_defaults", {"tcid": -1, "classes": classes}, max_rows=10)


def test_write_refused_by_database_even_without_guard(backend):
    with pytest.raises(DatabaseError, match="write attempt blocked"):
        backend._execute(UPDATE_NOTHING, {}, 10)
    with pytest.raises(DatabaseError, match="write attempt blocked"):
        backend._execute("DELETE FROM thinclient WHERE 1 = 0", {}, 10)


def test_secrets_denied_by_database(backend):
    for sql in ["SELECT epr_license_actkey FROM epr_ums_license_files",
                "SELECT terminalkey FROM thinclient",
                "SELECT pw FROM trusteeuser",
                "SELECT state FROM oauth2_authorization",
                "SELECT push_token FROM tpe_ios_devices",
                "SELECT * FROM thinclient"]:
        with pytest.raises(DatabaseError, match="permission denied"):
            backend.run(sql)


def test_ordinary_columns_readable(backend):
    backend.run("SELECT TOP 1 tcname, unit_id FROM thinclient")
    backend.run("SELECT TOP 1 state FROM thinclient_app_installation")


def test_catalog_marks_locked_columns(backend):
    recs = {r["table_name"]: r for r in backend.list_tables().as_records()}
    assert len(recs) > 300
    assert recs["thinclient"]["fully_readable"] is False and recs["thinclient"]["locked_columns"] >= 2
    assert recs["firmware"]["fully_readable"] is True
    cols = {c["column_name"]: c for c in backend.describe_table("trusteeuser")["columns"]}
    assert cols["pw"]["readable"] is False
    found = {(r[0], r[1]): r[3] for r in backend.find_columns("actkey").rows}
    assert found[("epr_ums_license_files", "epr_license_actkey")] is False


def test_describe_table_keys(backend):
    d = backend.describe_table("thinclient")
    kinds = {c["kind"] for c in d["constraints"]}
    assert "primary key" in kinds and "foreign key" in kinds
    assert any(c["direction"] == "incoming" for c in d["constraints"])


def test_sample_rows_skips_locked_columns(backend):
    res = backend.sample_rows("trusteeuser", 5)
    assert "pw" not in res.columns
    assert any("pw" in n for n in res.notes)


def test_encrypted_setting_masked_with_alias(backend):
    res = backend.run(
        "SELECT pvalue AS v FROM profileinstancesettings "
        "WHERE classname LIKE '%passphrase_crypt_password' AND LEN(pvalue) > 2"
    )
    for row in res.rows:
        assert row[0] == MASK


def test_row_cap(backend):
    res = backend.run("SELECT classname FROM pclass", max_rows=5)
    assert len(res.rows) == 5 and res.truncated


def test_booleans_are_bool(backend):
    res = backend.run("SELECT TOP 5 is_master_profile FROM profiles")
    assert all(isinstance(r[0], bool) for r in res.rows)


def test_guard_accepts_top(backend):
    sql = "SELECT TOP 3 tcname FROM thinclient ORDER BY tcname"
    check_select(sql, backend.dialect, secret_columns=not backend.column_lock)
    assert len(backend.run(sql).rows) <= 3
