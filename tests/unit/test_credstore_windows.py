"""Secret stores on Windows: real Credential Manager and DPAPI (CI runs these
on windows-latest, they skip elsewhere)."""

import sys
import uuid

import pytest

from igel_mcp import credstore as cs

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


def test_credential_manager_roundtrip(monkeypatch):
    monkeypatch.setattr(cs, "TARGET_PREFIX", f"igel-mcp-test-{uuid.uuid4().hex[:8]}/")
    store = cs.CredManStore()
    value = "pä55-" + uuid.uuid4().hex
    store.set("IGEL_MCP_DB_PASSWORD", value)
    try:
        assert store.get("IGEL_MCP_DB_PASSWORD") == value
        assert store.keys() == ["IGEL_MCP_DB_PASSWORD"]
    finally:
        assert store.delete("IGEL_MCP_DB_PASSWORD")
    assert store.get("IGEL_MCP_DB_PASSWORD") is None
    assert store.delete("IGEL_MCP_DB_PASSWORD") is False


def test_dpapi_file_roundtrip_and_no_plain_text(tmp_path):
    path = tmp_path / "secrets.dat"
    store = cs.DpapiFileStore(path)
    store.set("IGEL_MCP_IMI_PASSWORD", "machine-scope-secret")
    assert "machine-scope-secret" not in path.read_text("utf-8")
    assert cs.DpapiFileStore(path).get("IGEL_MCP_IMI_PASSWORD") == "machine-scope-secret"
    assert store.delete("IGEL_MCP_IMI_PASSWORD") and store.keys() == []
