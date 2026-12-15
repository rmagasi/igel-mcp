"""Keep every test away from the real user profile: AI app config files are
looked up under HOME, USERPROFILE, APPDATA and LOCALAPPDATA."""

import pytest


@pytest.fixture(autouse=True)
def _private_profile(tmp_path_factory, monkeypatch):
    home = tmp_path_factory.mktemp("profile")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("APPDATA", str(home / "AppData" / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(home / "AppData" / "Local"))


@pytest.fixture(autouse=True)
def _no_schema_check(monkeypatch):
    """The stand-in backends of most tests carry no schema version. The check
    has its own tests (test_schemacheck.py), which switch it on."""
    monkeypatch.setenv("IGEL_MCP_SCHEMA_CHECK", "off")
