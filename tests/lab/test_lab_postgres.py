import pytest

from igel_mcp.db import DatabaseError
from igel_mcp.masking import MASK

pytestmark = pytest.mark.lab


@pytest.fixture(autouse=True)
def _postgres_only(backend):
    if backend.dialect != "postgres":
        pytest.skip("PostgreSQL lab test")


def test_summary(backend):
    rec = backend.known("ums_summary").as_records()[0]
    assert rec["schema_version"].startswith("12.")
    assert rec["devices"] >= 1


def test_every_known_query_runs(backend):
    from igel_mcp.db.postgres_queries import QUERIES

    params = {"name": None, "state": None, "os_version": None, "key": "x", "tcid": -1,
              "dirid": -1, "recursive": True, "profileid": -1, "days": 30, "device": None,
              "user": None, "ids": [-1], "classes": ["x"], "pat": "%x%"}
    for name in QUERIES:
        backend.known(name, params)


def test_secret_column_refused_by_database(backend):
    with pytest.raises(DatabaseError, match="permission denied"):
        backend.run("SELECT pw FROM trusteeuser")


def test_write_refused_by_database_even_without_guard(backend):
    # Bypasses the SQL check on purpose: the database itself must refuse.
    with pytest.raises(DatabaseError):
        backend.run("UPDATE thinclient SET tccomment = tccomment")
    with pytest.raises(DatabaseError):
        backend.run("CREATE TABLE igel_mcp_write_test (i int)")


def test_session_is_read_only(backend):
    res = backend.run("SHOW transaction_read_only")
    assert res.rows[0][0] == "on"


def test_sample_rows_skips_locked_columns(backend):
    res = backend.sample_rows("trusteeuser", 5)
    assert "pw" not in res.columns
    assert any("pw" in n for n in res.notes)


def test_encrypted_setting_masked_with_alias(backend):
    res = backend.run(
        "SELECT pvalue AS v FROM profileinstancesettings "
        "WHERE classname LIKE '%passphrase_crypt_password' AND length(pvalue) > 2"
    )
    for row in res.rows:
        assert row[0] == MASK


def test_row_cap(backend):
    res = backend.run("SELECT classname FROM pclass", max_rows=5)
    assert len(res.rows) == 5 and res.truncated


def test_effective_settings_match_web_app(backend):
    """Lab setup of 2026-11-24, values confirmed in the Web App Device Configurator.
    Skipped when the Test-* profiles are gone."""
    import igel_mcp.server as server

    server._backend = backend
    names = {r["name"] for r in backend.known("list_profiles").as_records()}
    if not {"Test-Direct", "Test-Office", "Test-Tie-1", "Test-Tie-2"} <= names:
        pytest.skip("priority test profiles not present")
    devices = {r["name"] for r in backend.known("list_devices", {"name": None, "state": None,
                                                                  "os_version": None}).as_records()}
    if not {"tc01", "tc02"} <= devices:
        pytest.skip("tc01 or tc02 not present under that name (device registered again?)")

    def get(device, setting):
        res = server.ums_effective_settings(device, setting)
        return res["settings"][0]

    s = get("tc01", "indicatorposition")
    assert s["value"] == "<bottom-left>" and s["source"].startswith("profile Test-Direct")
    s = get("tc01", "keyboard.layout")
    assert s["value"] == "<de_CH>" and s["source"] == "device setting"
    s = get("tc02", "indicatorposition")
    assert s["value"] == "<bottom-right>" and s["source"].startswith("profile Test-Tie-2")
    s = get("tc02", "keyboard.layout")
    assert s["value"] == "<de_DE>" and s["overridden"][-1]["by"] == "device setting"


def test_license_and_session_secrets_locked(backend):
    for sql in ["SELECT epr_license_actkey FROM epr_ums_license_files",
                "SELECT terminalkey FROM thinclient",
                "SELECT authorization_code_value FROM oauth2_authorization",
                "SELECT push_token FROM tpe_ios_devices"]:
        with pytest.raises(DatabaseError, match="permission denied"):
            backend.run(sql)


def test_list_tables_not_cut_by_row_cap(backend):
    names = [r["table_name"] for r in backend.list_tables().as_records()]
    assert len(names) > 300 and "tc_license_status_info" in names
