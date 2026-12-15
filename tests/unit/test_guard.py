import pytest

from igel_mcp.guard import QueryRejected, check_select

ALLOWED = [
    "SELECT 1",
    "select tcname from rmlogin.thinclient where movedtobin is null",
    "SELECT tcname FROM rmlogin.thinclient;",
    "WITH RECURSIVE t AS (SELECT dirid FROM rmlogin.directories WHERE dirid = 1 "
    "UNION ALL SELECT d.dirid FROM rmlogin.directories d JOIN t ON d.memberof = t.dirid) "
    "SELECT * FROM t",
    "SELECT a FROM x UNION SELECT b FROM y",
    "SELECT classname FROM rmlogin.pclass WHERE classname ~* 'passw'",
    "SELECT count(*), max(state_update_time) FROM rmlogin.tc_connection_state",
    "SELECT 1 /* ; DELETE FROM x */",
    "SELECT x FROM generate_series(1, 10) x",
]

REJECTED = [
    "",
    "   ",
    "DELETE FROM rmlogin.thinclient",
    "UPDATE rmlogin.thinclient SET tcname = 'x'",
    "INSERT INTO rmlogin.thinclient (tcid) VALUES (1)",
    "DROP TABLE rmlogin.thinclient",
    "CREATE TABLE rmlogin.x (i int)",
    "SELECT 1; DELETE FROM rmlogin.thinclient",
    "SELECT 1; SELECT 2",
    "SELECT * INTO newtable FROM rmlogin.thinclient",
    "SELECT * FROM rmlogin.thinclient FOR UPDATE",
    "WITH d AS (DELETE FROM rmlogin.thinclient RETURNING *) SELECT * FROM d",
    "SELECT pg_sleep(10)",
    "SELECT pg_read_file('/etc/passwd')",
    "SELECT lo_import('/etc/passwd')",
    "SELECT set_config('default_transaction_read_only', 'off', false)",
    "SELECT nextval('seq')",
    "SELECT query_to_xml('delete from x', true, true, '')",
    "SET default_transaction_read_only = off",
    "BEGIN",
    "COMMIT",
    "COPY rmlogin.thinclient TO '/tmp/x'",
    "GRANT SELECT ON rmlogin.trusteeuser TO public",
    "TRUNCATE rmlogin.thinclient",
    "ALTER ROLE mcp_reader SET default_transaction_read_only = off",
    "VACUUM",
    'SELECT "pg_sleep"(1)',
    "SELECT pg_catalog.pg_sleep(1)",
    "SELECT PG_SLEEP(1)",
    "SELECT (SELECT pg_read_file('x'))",
    "SELECT * FROM rmlogin.thinclient FOR SHARE",
    "EXPLAIN ANALYZE DELETE FROM rmlogin.thinclient",
    "SELECT * FROM dblink('host=x', 'delete from y') AS t(i int)",
    "CALL do_something()",
    "DO $$ BEGIN END $$",
    "PREPARE p AS DELETE FROM x",
    "LISTEN chan",
]


@pytest.mark.parametrize("sql", ALLOWED)
def test_allowed(sql):
    check_select(sql, "postgres")


@pytest.mark.parametrize("sql", REJECTED)
def test_rejected(sql):
    with pytest.raises(QueryRejected):
        check_select(sql, "postgres")


def test_tsql_functions_rejected():
    with pytest.raises(QueryRejected):
        check_select("SELECT * FROM OPENROWSET('x', 'y', 'z')", "tsql")
    with pytest.raises(QueryRejected):
        check_select("EXEC xp_cmdshell 'dir'", "tsql")
    check_select("SELECT TOP 5 tcname FROM rmlogin.thinclient", "tsql")


DERBY_SECRET = [
    "SELECT pw FROM trusteeuser",
    "SELECT pw AS x FROM trusteeuser",
    "SELECT x FROM (SELECT pw AS x FROM trusteeuser) t",
    "SELECT SUBSTR(t.pw, 1, 10) FROM trusteeuser t",
    "SELECT private_key FROM certificate",
    "SELECT client_secret FROM oauth2_registered_client",
    "VALUES SYSCS_UTIL.SYSCS_GET_DATABASE_PROPERTY('derby.user.rmlogin')",
    "SELECT SYSCS_UTIL.SYSCS_GET_DATABASE_PROPERTY('derby.user.rmlogin') FROM SYSIBM.SYSDUMMY1",
    'SELECT * FROM "SYSCS_DIAG".LOCK_TABLE',
]


@pytest.mark.parametrize("sql", DERBY_SECRET)
def test_derby_secret_columns_rejected(sql):
    with pytest.raises(QueryRejected):
        check_select(sql, "derby", secret_columns=True)


def test_derby_plain_select_allowed():
    check_select("SELECT tcname, unit_id FROM thinclient FETCH FIRST 5 ROWS ONLY", "derby",
                 secret_columns=True)
    check_select("SELECT id, permissions FROM trusteeuser", "derby", secret_columns=True)



@pytest.mark.parametrize("sql", [
    "SELECT epr_license_actkey FROM epr_ums_license_files",
    "SELECT terminalkey FROM thinclient",
    "SELECT state FROM oauth2_authorization",
    "SELECT o.attributes FROM oauth2_authorization o",
])
def test_derby_new_secret_columns_rejected(sql):
    with pytest.raises(QueryRejected):
        check_select(sql, "derby", secret_columns=True)


def test_derby_generic_names_allowed_elsewhere():
    check_select("SELECT state FROM thinclient_app_installation", "derby", secret_columns=True)


# -- no column lock (embedded database): columns read without naming them ------

DERBY_UNNAMED = [
    "SELECT * FROM certificate",
    "SELECT * FROM certificate AS x(c1, c2, c3)",
    "SELECT x.c3 FROM certificate AS x(c1, c2, c3)",
    "SELECT c.* FROM certificate c",
    "SELECT t.tcname, c.* FROM thinclient t JOIN firmware c ON c.firmwareid = t.firmwareid",
    "SELECT y FROM (SELECT * FROM trusteeuser) t(x, y)",
    "SELECT a FROM (SELECT * FROM oauth2_authorization) t",
    'SELECT * FROM "CERTIFICATE"',
    "SELECT * FROM rmlogin.thinclienthassecret",
    "SELECT * FROM tpe_ios_devices",
    "SELECT * FROM firmware UNION ALL SELECT * FROM certificate",
    "SELECT tcname FROM thinclient WHERE tcid IN (SELECT * FROM thinclienthassecret)",
]


@pytest.mark.parametrize("sql", DERBY_UNNAMED)
def test_no_column_lock_star_and_renamed_columns_rejected(sql):
    with pytest.raises(QueryRejected, match=r"SELECT \* is not allowed|column list on a table alias"):
        check_select(sql, "derby", secret_columns=True)


@pytest.mark.parametrize("sql", [
    "SELECT * FROM firmware",
    "SELECT f.* FROM firmware f",
    "SELECT * FROM directories AS d(a, b, c)",
    "SELECT COUNT(*) FROM certificate",
    "SELECT COUNT(*) AS n, MAX(tcid) FROM thinclient",
    "SELECT tcname, unit_id FROM thinclient t WHERE EXISTS (SELECT 1 FROM firmware f WHERE f.firmwareid = t.firmwareid)",
])
def test_no_column_lock_harmless_queries_still_pass(sql):
    check_select(sql, "derby", secret_columns=True)


def test_star_rejection_names_the_table_and_the_way_out():
    with pytest.raises(QueryRejected) as err:
        check_select("SELECT * FROM thinclient t JOIN certificate c ON 1 = 1", "derby", secret_columns=True)
    text = str(err.value)
    assert "certificate, thinclient" in text and "db_describe_table" in text


def test_with_a_column_lock_the_database_decides():
    # PostgreSQL and SQL Server refuse the secret columns themselves
    check_select("SELECT * FROM certificate", "postgres")
    check_select("SELECT TOP 5 * FROM certificate", "tsql")
