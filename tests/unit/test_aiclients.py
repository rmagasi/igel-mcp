"""The AI app config files the wizard writes."""

import json

import pytest

from igel_mcp import aiclients as ai

EXE = r"C:\Program Files\igel-mcp\igel-mcp.exe"
ENV = r"C:\Users\anna\AppData\Roaming\igel-mcp\igel-mcp.env"


def _toml(text):
    return ai._toml_loads(text)


def test_codex_entry_keeps_backslashes_and_other_content(tmp_path):
    cfg = tmp_path / "config.toml"
    cfg.write_text('# my settings\nmodel = "gpt-5"\n\n[mcp_servers.other]\ncommand = "npx"\n', "utf-8")
    backup = ai.register(ai.by_id("chatgpt"), cfg, EXE, tmp_path / "x" / "igel-mcp.env")
    text = cfg.read_text("utf-8")
    data = _toml(text)
    assert text.startswith("# my settings") and data["model"] == "gpt-5"
    assert data["mcp_servers"]["other"]["command"] == "npx"
    assert data["mcp_servers"]["igel"]["command"] == EXE
    assert f"command = '{EXE}'" in text          # literal string, no escapes to get wrong
    assert backup and backup.read_text("utf-8").startswith("# my settings")


def test_codex_entry_is_replaced_not_duplicated(tmp_path):
    cfg = tmp_path / "config.toml"
    cfg.write_text("[mcp_servers.igel]\ncommand = 'old.exe'\n\n[mcp_servers.igel.env]\nA = '1'\n\n[tui]\nx = 1\n", "utf-8")
    ai.register(ai.by_id("chatgpt"), cfg, EXE, tmp_path / "s.env")
    text = cfg.read_text("utf-8")
    data = _toml(text)
    assert text.count("[mcp_servers.igel]") == 1 and "old.exe" not in text
    assert "env" not in data["mcp_servers"]["igel"] and data["tui"]["x"] == 1


def test_broken_toml_is_left_alone(tmp_path):
    cfg = tmp_path / "config.toml"
    broken = 'args = ["F:\\deepseek\\start.ps1"]\n'     # \d is not a TOML escape
    cfg.write_text(broken, "utf-8")
    with pytest.raises(ValueError, match="not valid TOML"):
        ai.register(ai.by_id("chatgpt"), cfg, EXE, tmp_path / "s.env")
    assert cfg.read_text("utf-8") == broken and not list(tmp_path.glob("*.bak-*"))


def test_quote_in_path_uses_an_escaped_string():
    assert ai.toml_str("C:\\it's\\x") == '"C:\\\\it\'s\\\\x"'
    value = "C:\\it's"
    assert _toml("a = " + ai.toml_str(value))["a"] == value


def test_copilot_entry_format(tmp_path):
    cfg = tmp_path / "mcp-config.json"
    cfg.write_text(json.dumps({"mcpServers": {"github": {"type": "http", "url": "https://x"}}}), "utf-8")
    ai.register(ai.by_id("copilot"), cfg, EXE, tmp_path / "s.env")
    servers = json.loads(cfg.read_text("utf-8"))["mcpServers"]
    assert servers["github"]["url"] == "https://x"
    assert servers["igel"] == {"type": "local", "command": EXE, "args": ["--env-file", str(tmp_path / "s.env")],
                               "tools": ["*"]}


def test_gemini_keeps_its_other_settings(tmp_path):
    cfg = tmp_path / "settings.json"
    cfg.write_text(json.dumps({"ui": {"theme": "dark"}}), "utf-8")
    ai.register(ai.by_id("gemini"), cfg, EXE, tmp_path / "s.env")
    data = json.loads(cfg.read_text("utf-8"))
    assert data["ui"]["theme"] == "dark" and data["mcpServers"]["igel"]["command"] == EXE


def test_new_file_is_created_without_backup(tmp_path):
    cfg = tmp_path / ".gemini" / "settings.json"
    assert ai.register(ai.by_id("gemini"), cfg, EXE, tmp_path / "s.env") is None and cfg.is_file()


def test_references_finds_apps_using_a_settings_file(tmp_path, monkeypatch):
    claude, codex = tmp_path / "claude.json", tmp_path / "config.toml"
    monkeypatch.setattr(ai, "CLIENTS", [
        ai.Client("claude", "Claude Desktop", "", lambda: [claude], lambda: False, "json", ai.by_id("claude").entry),
        ai.Client("chatgpt", "ChatGPT", "", lambda: [codex], lambda: False, "toml", ai.by_id("chatgpt").entry)])
    ai.register(ai.CLIENTS[0], claude, EXE, __import__("pathlib").Path(ENV))
    ai.register(ai.CLIENTS[1], codex, EXE, __import__("pathlib").Path(ENV))
    assert ai.references(__import__("pathlib").Path(ENV)) == ["Claude Desktop", "ChatGPT"]


def test_ids_and_names():
    assert [(c.id, c.name) for c in ai.CLIENTS] == [
        ("claude", "Claude Desktop"), ("chatgpt", "ChatGPT"), ("copilot", "GitHub Copilot"), ("gemini", "Gemini CLI")]


def test_claude_virtual_place_counts_only_when_claude_made_its_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(ai.sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    classic = tmp_path / "Roaming" / "Claude" / "claude_desktop_config.json"
    assert ai.claude_config_paths() == [classic]
    pkg = tmp_path / "Local" / "Packages" / "Claude_pzs8sxrjxfjjc"
    pkg.mkdir(parents=True)                               # the package folder alone is not enough
    assert ai.claude_config_paths() == [classic]
    assert ai.claude_targets() == []
    virtual = pkg / "LocalCache" / "Roaming" / "Claude"
    virtual.mkdir(parents=True)                           # Claude Desktop made it: now it counts, and first
    assert ai.claude_config_paths() == [virtual / "claude_desktop_config.json", classic]
    assert ai.claude_targets() == [virtual / "claude_desktop_config.json"]


def test_claude_data_folder_comes_first_and_all_live_places_get_the_entry(tmp_path, monkeypatch):
    monkeypatch.setattr(ai.sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    data = tmp_path / "Local" / "Claude-Data" / "claude_pzs8sxrjxfjjc"
    virtual = tmp_path / "Local" / "Packages" / "Claude_pzs8sxrjxfjjc" / "LocalCache" / "Roaming" / "Claude"
    data.mkdir(parents=True)
    virtual.mkdir(parents=True)
    (tmp_path / "Roaming" / "Claude").mkdir(parents=True)
    paths = ai.claude_config_paths()
    assert paths[0] == data / "claude_desktop_config.json"
    assert paths[1] == virtual / "claude_desktop_config.json"
    assert ai.claude_targets() == paths
    assert ai.by_id("claude").detect()


def test_register_never_creates_a_claude_folder(tmp_path):
    """0.1.0 made ...\\Packages\\Claude_<id>\\LocalCache\\Roaming\\Claude itself. Claude Desktop then used
    that folder as its data folder and its workspace no longer started."""
    claude = ai.by_id("claude")
    missing = tmp_path / "Packages" / "Claude_x" / "LocalCache" / "Roaming" / "Claude" / "claude_desktop_config.json"
    with pytest.raises(ValueError, match="Start Claude Desktop once"):
        ai.register(claude, missing, "igel-mcp.exe", tmp_path / "igel-mcp.env")
    assert not (tmp_path / "Packages").exists()
    missing.parent.mkdir(parents=True)                    # once Claude Desktop made the folder it works
    ai.register(claude, missing, "igel-mcp.exe", tmp_path / "igel-mcp.env")
    assert "igel" in missing.read_text("utf-8")


def test_claude_targets_skip_places_without_the_app(tmp_path, monkeypatch):
    monkeypatch.setattr(ai.sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    data = tmp_path / "Local" / "Claude-Data" / "claude_x"
    data.mkdir(parents=True)
    assert ai.claude_targets() == [data / "claude_desktop_config.json"]
