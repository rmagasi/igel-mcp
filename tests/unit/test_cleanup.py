"""igel-mcp cleanup and what the uninstaller removes (review M2)."""

import json
import subprocess

import pytest

from igel_mcp import aiclients as ai
from igel_mcp import cleanup
from igel_mcp import credstore as cs
from igel_mcp import serversetup as ss
from igel_mcp import setupcore as sc
from igel_mcp import winservice as ws

OURS = {"command": "C:\\Program Files\\igel-mcp\\igel-mcp.exe", "args": ["--env-file", "x", "connect"]}


def client(kind):
    return next(c for c in ai.CLIENTS if c.kind == kind)


def test_json_entry_is_removed_and_the_rest_stays():
    text = json.dumps({"mcpServers": {"igel": OURS, "other": {"command": "x"}}, "theme": "dark"})
    out = json.loads(ai.without_entry(client("json"), text))
    assert out == {"mcpServers": {"other": {"command": "x"}}, "theme": "dark"}


def test_nothing_to_remove_leaves_the_file_alone():
    c = client("json")
    assert ai.without_entry(c, "") is None
    assert ai.without_entry(c, "{broken") is None
    assert ai.without_entry(c, json.dumps({"mcpServers": {"other": {}}})) is None
    # an entry named igel that starts another program is not ours
    assert ai.without_entry(c, json.dumps({"mcpServers": {"igel": {"command": "node", "args": ["x.js"]}}})) is None


def test_toml_entry_is_removed_with_its_sub_tables_and_comments_stay():
    text = ("# my codex config\nmodel = 'x'\n\n[mcp_servers.other]\ncommand = 'o'\n\n"
            "[mcp_servers.igel]\ncommand = 'C:\\\\igel-mcp\\\\igel-mcp.exe'\nargs = ['a']\n\n"
            "[mcp_servers.igel.env]\nX = '1'\n\n[other]\nkey = 1\n")
    out = ai.without_entry(client("toml"), text)
    assert "igel" not in out and "# my codex config" in out
    assert "[mcp_servers.other]" in out and "[other]" in out and "key = 1" in out
    assert ai.without_entry(client("toml"), "[mcp_servers.other]\ncommand = 'o'\n") is None
    assert ai.without_entry(client("toml"), "not = [valid") is None


def test_unregister_keeps_a_backup(tmp_path):
    cfg = tmp_path / "claude_desktop_config.json"
    cfg.write_text(json.dumps({"mcpServers": {"igel": OURS}}), "utf-8")
    backup = ai.unregister(client("json"), cfg)
    assert backup is not None and "igel" in backup.read_text("utf-8")
    assert json.loads(cfg.read_text("utf-8")) == {"mcpServers": {}}
    assert ai.unregister(client("json"), cfg) is None                 # second run: nothing to do
    assert ai.unregister(client("json"), tmp_path / "missing.json") is None


def test_apps_goes_through_every_place_of_every_app(tmp_path, monkeypatch):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    for f in (a, b):
        f.write_text(json.dumps({"mcpServers": {"igel": OURS, "keep": {"command": "k"}}}), "utf-8")
    c = client("json")
    monkeypatch.setattr(ai, "CLIENTS", [ai.Client(c.id, c.name, c.note, lambda: [a, b, tmp_path / "none.json"],
                                                  lambda: True, "json", c.entry)])
    done = cleanup.apps()
    assert len(done) == 2 and all("igel entry removed" in line for line in done)
    assert "igel" not in a.read_text("utf-8") + b.read_text("utf-8") and "keep" in a.read_text("utf-8")
    assert cleanup.apps() == []


def test_user_data_removes_secrets_settings_and_log(tmp_path, monkeypatch):
    roaming, local = tmp_path / "Roaming" / "igel-mcp", tmp_path / "Local" / "igel-mcp"
    for folder in (roaming, local):
        folder.mkdir(parents=True)
        (folder / "file.txt").write_text("x")
    monkeypatch.setattr(sc, "default_settings_path", lambda: roaming / "igel-mcp.env")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    store = cs.MemoryStore()
    store.set("IGEL_MCP_CONNECT_TOKEN", "igmcp_x")
    done = cleanup.user_data(store)
    assert not roaming.exists() and not local.exists() and not store.get("IGEL_MCP_CONNECT_TOKEN")
    assert "IGEL_MCP_CONNECT_TOKEN" in done[0] and "igmcp_x" not in "\n".join(done)
    assert cleanup.user_data(store) == []


class Fake:
    def __init__(self, service=True, rule=True):
        self.service, self.rule, self.calls = service, rule, []

    def __call__(self, cmd):
        self.calls.append(" ".join(cmd[:4]))
        code = 0
        if cmd[:2] == ["sc.exe", "query"]:
            code = 0 if self.service else 1060
        elif cmd[:2] == ["sc.exe", "delete"]:
            self.service = False
        elif cmd[0] == "netsh" and cmd[3] == "show":
            code = 0 if self.rule else 1
        elif cmd[0] == "netsh" and cmd[3] == "delete":
            self.rule = False
        return subprocess.CompletedProcess(cmd, code, "", "")


def test_server_removes_service_and_rule_and_is_quiet_on_a_client_pc():
    run = Fake()
    done = cleanup.server(run)
    assert done == ["service igel-mcp removed", "firewall rule 'igel-mcp server mode' removed"]
    assert not run.service and not run.rule
    run = Fake(service=False, rule=False)
    assert cleanup.server(run) == []
    assert not [c for c in run.calls if "delete" in c or "stop" in c]      # nothing touched
    assert cleanup.FIREWALL_RULE == ss.FIREWALL_RULE and ws.SERVICE_NAME == "igel-mcp"


def test_server_data_only_removes_the_igel_mcp_folder(tmp_path, monkeypatch):
    root = tmp_path / "igel-mcp"
    (root / "config").mkdir(parents=True)
    monkeypatch.setattr(ws, "data_root", lambda: root)
    assert cleanup.server_data() == [f"{root} removed"]
    monkeypatch.setattr(ws, "data_root", lambda: tmp_path)             # a wrong root is never deleted
    assert cleanup.server_data() == [] and tmp_path.exists()


def test_run_combines_the_parts(monkeypatch):
    for name in ("apps", "user_data", "server", "server_data"):
        monkeypatch.setattr(cleanup, name, lambda name=name: [name])
    assert cleanup.run() == ["apps"]
    assert cleanup.run(data=True) == ["apps", "user_data"]
    assert cleanup.run(with_apps=False, with_server=True) == ["server"]
    assert cleanup.run(data=True, with_server=True) == ["apps", "user_data", "server", "server_data"]


def test_cleanup_with_data_needs_a_yes_when_nobody_can_answer(monkeypatch, capsys):
    import io
    import sys

    import igel_mcp.server as srv
    monkeypatch.setattr(sys, "argv", ["igel-mcp", "cleanup", "--data"])
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    monkeypatch.setattr(cleanup, "run", lambda **k: pytest.fail("nothing may be removed"))
    with pytest.raises(SystemExit) as e:
        srv.main()
    assert e.value.code == 2 and "--yes" in capsys.readouterr().err


def test_registered_names_the_apps_with_our_entry(tmp_path, monkeypatch):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps({"mcpServers": {"igel": OURS}}), "utf-8")
    b.write_text(json.dumps({"mcpServers": {"igel": {"command": "node"}}}), "utf-8")     # not ours
    c = client("json")
    monkeypatch.setattr(ai, "CLIENTS", [
        ai.Client("one", "App One", "", lambda: [tmp_path / "none.json", a], lambda: True, "json", c.entry),
        ai.Client("two", "App Two", "", lambda: [b], lambda: True, "json", c.entry)])
    assert ai.registered() == ["App One"]
    cleanup.apps()
    assert ai.registered() == []
