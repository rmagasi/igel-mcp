"""Lab tests for the embedded Derby database, run on the UMS server itself."""

import pytest

from igel_mcp.db import DatabaseError
from igel_mcp.guard import QueryRejected, check_select
from igel_mcp.masking import MASK

pytestmark = pytest.mark.lab


@pytest.fixture(autouse=True)
def _derby_only(backend):
    if backend.dialect != "derby":
        pytest.skip("Derby lab test")


def test_summary(backend):
    rec = backend.known("ums_summary").as_records()[0]
    assert rec["schema_version"].startswith("12.")
    assert rec["devices"] >= 1


def test_every_known_query_runs(backend):
    from igel_mcp.db.portable_queries import QUERIES

    params = {"name": None, "state": None, "os_version": None, "key": "x", "tcid": -1,
              "dirid": -1, "recursive": True, "profileid": -1, "days": 30, "device": None,
              "user": None, "ids": [-1], "classes": ["x"], "pat": "%x%"}
    for name in QUERIES:
        backend.known(name, params)


def test_same_query_names_as_postgres():
    from igel_mcp.db.portable_queries import QUERIES as D
    from igel_mcp.db.postgres_queries import QUERIES as P

    assert set(D) == set(P)


UPDATE_NOTHING = "UPDATE thinclient SET tcname = tcname WHERE 1 = 0"  # changes no row


def test_write_refused_by_driver_without_guard(backend):
    with pytest.raises(DatabaseError, match="write attempt blocked"):
        backend._execute(UPDATE_NOTHING, {}, 10)


def test_write_refused_by_read_only_user(backend):
    """executeUpdate on a connection that is not set read-only: only the
    Derby user mcp_reader (derby.database.readOnlyAccessUsers) stops it."""
    conn = backend._connect()
    try:
        conn.setReadOnly(False)
        stmt = conn.createStatement()
        with pytest.raises(Exception) as info:
            stmt.executeUpdate(UPDATE_NOTHING)
        assert str(info.value.getSQLState()) in ("25502", "25503")
    finally:
        conn.rollback()
        conn.close()


def test_secret_column_blocked_by_guard():
    with pytest.raises(QueryRejected):
        check_select("SELECT pw AS x FROM trusteeuser", "derby", secret_columns=True)


def test_sample_rows_masks_secret_columns(backend):
    res = backend.sample_rows("trusteeuser", 5)
    i = res.columns.index("pw")
    assert all(r[i] in (None, MASK) for r in res.rows)


def test_find_columns_marks_secrets_unreadable(backend):
    rows = backend.find_columns("passw").as_records()
    assert rows and not any(r["readable"] for r in rows if "password" in r["column_name"])


def test_row_cap(backend):
    res = backend.run("SELECT classname FROM pclass", max_rows=5)
    assert len(res.rows) == 5 and res.truncated


def test_postgres_booleans_come_back_as_bool(backend):
    res = backend.run("SELECT is_error, COUNT(*) AS n FROM thinclient_app_installation GROUP BY is_error")
    assert res.rows and all(isinstance(r[0], bool) for r in res.rows)
    assert all(isinstance(r[1], int) and not isinstance(r[1], bool) for r in res.rows)


def test_app_overview_is_error_bool(backend):
    rows = backend.known("app_overview").as_records()
    assert rows and all(isinstance(r["is_error"], bool) for r in rows)
