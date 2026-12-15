"""Secret store: secrets outside the settings file."""

import io
import os

import pytest

from igel_mcp import credstore as cs
from igel_mcp import server
from igel_mcp.config import load_env_file


@pytest.fixture
def store(monkeypatch):
    for key in cs.SECRET_KEYS + ("IGEL_MCP_ENV_FILE", "IGEL_MCP_DB_HOST", cs.STORE_ENV):
        monkeypatch.delenv(key, raising=False)
    s = cs.MemoryStore()
    cs.use_store(s)
    yield s
    cs.use_store(None)


def test_store_fills_missing_secret(store, monkeypatch):
    store.set("IGEL_MCP_DB_PASSWORD", "from-store")
    load_env_file()
    assert os.environ["IGEL_MCP_DB_PASSWORD"] == "from-store"
    monkeypatch.delenv("IGEL_MCP_DB_PASSWORD")


def test_environment_and_file_win_over_store(store, tmp_path, monkeypatch):
    store.set("IGEL_MCP_DB_PASSWORD", "from-store")
    store.set("IGEL_MCP_IMI_PASSWORD", "from-store")
    env = tmp_path / "s.env"
    env.write_text("IGEL_MCP_IMI_PASSWORD=from-file\n", "utf-8")
    monkeypatch.setenv("IGEL_MCP_ENV_FILE", str(env))
    monkeypatch.setenv("IGEL_MCP_DB_PASSWORD", "from-env")
    load_env_file()
    assert os.environ["IGEL_MCP_DB_PASSWORD"] == "from-env"
    assert os.environ["IGEL_MCP_IMI_PASSWORD"] == "from-file"
    monkeypatch.delenv("IGEL_MCP_IMI_PASSWORD")


def test_only_secret_keys_are_stored(store):
    with pytest.raises(cs.StoreError):
        store.set("IGEL_MCP_DB_HOST", "x")


def test_import_moves_secrets_and_keeps_the_rest(store, tmp_path):
    env = tmp_path / "s.env"
    env.write_text("# lab\nIGEL_MCP_DB_HOST=sql01\nIGEL_MCP_DB_PASSWORD=pw1\nIGEL_MCP_IMI_PASSWORD=\n", "utf-8")
    assert cs.plaintext_secrets(env) == ["IGEL_MCP_DB_PASSWORD"]
    assert cs.import_env_file(env, store) == ["IGEL_MCP_DB_PASSWORD"]
    text = env.read_text("utf-8")
    assert "pw1" not in text and "IGEL_MCP_DB_HOST=sql01" in text and "# lab" in text
    assert store.get("IGEL_MCP_DB_PASSWORD") == "pw1"
    assert cs.plaintext_secrets(env) == []


def test_cli_set_from_stdin_and_list_without_values(store, monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("s3cret\n"))
    with pytest.raises(SystemExit) as exc:
        server.main(["secret", "set", "IGEL_MCP_IMI_PASSWORD", "--stdin"])
    assert exc.value.code == 0 and store.get("IGEL_MCP_IMI_PASSWORD") == "s3cret"
    with pytest.raises(SystemExit):
        server.main(["secret", "list"])
    out = capsys.readouterr()
    assert "IGEL_MCP_IMI_PASSWORD" in out.out and "s3cret" not in out.out + out.err


def test_cli_rejects_unknown_key(store, capsys):
    with pytest.raises(SystemExit) as exc:
        server.main(["secret", "delete", "IGEL_MCP_DB_HOST"])
    assert exc.value.code == 2 and "not a secret setting" in capsys.readouterr().err


def test_no_store_off_windows(monkeypatch):
    cs.use_store(None)
    monkeypatch.delenv(cs.STORE_ENV, raising=False)
    monkeypatch.setattr(cs.sys, "platform", "linux")
    assert cs.store_kind() == "none" and cs.open_store() is None
    monkeypatch.setenv(cs.STORE_ENV, "vault")
    with pytest.raises(cs.StoreError):
        cs.store_kind()
