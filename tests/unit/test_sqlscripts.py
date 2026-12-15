"""igel-mcp sql: the setup scripts shipped with the package."""

import pytest

from igel_mcp import server
from igel_mcp.sqlscripts import ScriptError, needs_password, render


def test_mssql_fills_names_keeps_password_placeholder():
    text = render("mssql", "umsdb", "rmlogin")
    assert "<database>" not in text and "<schema>" not in text
    assert "USE [umsdb]" in text and "[rmlogin].[trusteeuser] ([pw])" in text
    assert needs_password(text)


def test_mssql_deny_only_has_no_login_or_user():
    text = render("mssql", "umsdb", "rmlogin", deny_only=True)
    assert "CREATE LOGIN" not in text and "CREATE USER" not in text
    assert text.count("DENY SELECT ON") == 34 and "USE [umsdb]" in text
    assert not needs_password(text)


def test_postgres_schema_replaces_every_reference():
    text = render("postgres", schema="ums")
    code = [l for l in text.splitlines() if not l.lstrip().startswith("--")]
    assert not any("rmlogin" in l for l in code)
    assert "ums.%I" in text and "table_schema = 'ums'" in text


def test_derby_has_password_placeholder_only():
    assert needs_password(render("derby"))
    with pytest.raises(ScriptError):
        render("derby", database="rmdb")


@pytest.mark.parametrize("bad", ["ums db", "x;drop", "a]b", ""])
def test_names_are_checked(bad):
    with pytest.raises(ScriptError):
        render("mssql", database=bad)


def test_cli_writes_utf8_file_and_hints(tmp_path, capsys):
    out = tmp_path / "reader.sql"
    with pytest.raises(SystemExit) as exc:
        server.main(["sql", "mssql", "--database", "umsdb", "-o", str(out)])
    assert exc.value.code == 0
    err = capsys.readouterr().err
    assert "<schema>" in err and "choose a password" in err
    assert "USE [umsdb]" in out.read_text(encoding="utf-8")


def test_cli_rejects_option_for_wrong_type(capsys):
    with pytest.raises(SystemExit) as exc:
        server.main(["sql", "postgres", "--deny-only"])
    assert exc.value.code == 2 and "PostgreSQL" in capsys.readouterr().err


def test_login_of_its_own():
    from igel_mcp.sqlscripts import ScriptError, render

    text = render("mssql", "umsdb", "rmlogin", login="mcp_reader_pc01")
    assert "CREATE LOGIN [mcp_reader_pc01]" in text and text.count("TO [mcp_reader_pc01]") == 34
    assert "[mcp_reader]" not in text
    deny = render("mssql", "umsdb", "rmlogin", deny_only=True, login="mcp_reader_pc01")
    assert "CREATE LOGIN" not in deny and deny.count("TO [mcp_reader_pc01]") == 34
    pg = render("postgres", login="mcp_reader_pc01")
    assert "mcp_reader_pc01" in pg and "mcp_reader " not in pg.replace("mcp_reader_pc01", "")
    assert render("mssql", "umsdb", "rmlogin", login="mcp_reader") == render("mssql", "umsdb", "rmlogin")
    for bad in ("x]; DROP TABLE t", "a b", "", "x" * 64):
        with pytest.raises(ScriptError):
            render("mssql", "umsdb", "rmlogin", login=bad)
    with pytest.raises(ScriptError, match="Derby"):
        render("derby", login="mcp_reader_pc01")
