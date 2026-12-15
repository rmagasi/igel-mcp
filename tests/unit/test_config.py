import pytest

from igel_mcp.config import ConfigError, load_db_config


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    import os

    for key in list(os.environ):
        if key.startswith("IGEL_MCP_"):
            monkeypatch.delenv(key)


def test_no_host_means_no_database():
    assert load_db_config() is None


def test_env_file_fills_missing_values(tmp_path, monkeypatch):
    f = tmp_path / "lab.env"
    f.write_text("\ufeff# comment\nIGEL_MCP_DB_PASSWORD=p$ss#w\"rd\nOTHER=x\n", encoding="utf-8")
    monkeypatch.setenv("IGEL_MCP_ENV_FILE", str(f))
    monkeypatch.setenv("IGEL_MCP_DB_HOST", "db")
    monkeypatch.setenv("IGEL_MCP_DB_NAME", "umsdb")
    monkeypatch.setenv("IGEL_MCP_DB_USER", "mcp_reader")
    cfg = load_db_config()
    assert cfg.password == 'p$ss#w"rd'
    assert "p$ss" not in repr(cfg)


def test_explicit_env_wins_over_file(tmp_path, monkeypatch):
    f = tmp_path / "lab.env"
    f.write_text("IGEL_MCP_DB_USER=from_file\nIGEL_MCP_DB_PASSWORD=x\n", encoding="utf-8")
    monkeypatch.setenv("IGEL_MCP_ENV_FILE", str(f))
    monkeypatch.setenv("IGEL_MCP_DB_HOST", "db")
    monkeypatch.setenv("IGEL_MCP_DB_NAME", "umsdb")
    monkeypatch.setenv("IGEL_MCP_DB_USER", "explicit")
    assert load_db_config().user == "explicit"


def test_missing_env_file_is_a_clear_error(monkeypatch):
    monkeypatch.setenv("IGEL_MCP_ENV_FILE", "/nonexistent/lab.env")
    monkeypatch.setenv("IGEL_MCP_DB_HOST", "db")
    with pytest.raises(ConfigError, match="IGEL_MCP_ENV_FILE"):
        load_db_config()


def test_missing_settings_listed(monkeypatch):
    monkeypatch.setenv("IGEL_MCP_DB_HOST", "db")
    with pytest.raises(ConfigError, match="IGEL_MCP_DB_USER"):
        load_db_config()
