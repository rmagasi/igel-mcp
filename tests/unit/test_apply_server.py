"""A failed re-apply leaves server mode up with its previous settings (review M8)."""

import subprocess

import pytest

from igel_mcp import credstore, serversetup as ss, tokens as tk
from igel_mcp import winservice as ws

ENTRY = tk.new_token("pc1")[1]


secured: list = []


class Fake:
    def __init__(self, installed=True, firewall_ok=True):
        self.installed, self.firewall_ok, self.calls, self.state = installed, firewall_ok, [], "RUNNING"

    def __call__(self, cmd):
        self.calls.append(" ".join(cmd[:3]))
        out, code = "", 0
        if cmd[:2] == ["sc.exe", "stop"]:
            self.state = "STOPPED"
        elif cmd[:2] == ["sc.exe", "start"]:
            self.state = "RUNNING"
        elif cmd[:2] == ["sc.exe", "query"]:
            out = f"STATE : 4 {self.state}"
        elif "add" in cmd and not self.firewall_ok:
            code, out = 1, "access denied"
        return subprocess.CompletedProcess(cmd, code, out, "")


@pytest.fixture
def env(tmp_path, monkeypatch):
    class Store:
        def __init__(self, path):
            self.path = path

        def set(self, key, value):
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(f"{key}=new")

    monkeypatch.setattr(ws, "data_root", lambda: tmp_path)
    monkeypatch.setattr(ws, "env_file", lambda: tmp_path / "config" / "server.env")
    monkeypatch.setattr(ws, "program", lambda: ["igel-mcp.exe"])
    monkeypatch.setattr(ws, "sc_config_args", lambda program: ["sc.exe", "config", "igel-mcp"])
    monkeypatch.setattr(ws, "install", lambda start=False: "service installed")
    monkeypatch.setattr(ws, "check_data_root", lambda root=None: None)     # tested in test_data_root.py
    monkeypatch.setattr(ws, "secure_data_root", lambda root, run=None, owner=None: secured.append(root))
    monkeypatch.setattr(ws, "icacls_args", lambda root: [])
    monkeypatch.setattr(credstore, "machine_store_path", lambda: tmp_path / "config" / "secrets.bin")
    monkeypatch.setattr(credstore, "DpapiFileStore", Store)
    monkeypatch.setattr(ss, "cert_info", lambda pem: {"self_signed": True})
    monkeypatch.setattr(ss, "firewall_commands", lambda port, remote: [["netsh", "advfirewall", "firewall", "x", "add"]])
    for sub in ("config", "tls"):
        (tmp_path / sub).mkdir()
    (tmp_path / "config" / "server.env").write_text("OLD=1\n")
    (tmp_path / "config" / "secrets.bin").write_text("old secrets")
    cert, key = ss.tls_paths(tmp_path)
    cert.write_text("old cert")
    key.write_text("old key")
    return tmp_path


def apply(run, **over):
    args = dict(db={}, imi={}, secrets={"IGEL_MCP_DB_PASSWORD": "x"}, port=8765, names=["ums"],
                tokens_raw=ENTRY, cert_pem=b"new cert", key_pem=b"new key", remote=["10.0.0.1"],
                run=run, wait_s=2)
    args.update(over)
    return ss.apply_server(**args)


def old_state(root):
    cert, key = ss.tls_paths(root)
    return ((root / "config" / "server.env").read_text(), cert.read_text(), key.read_text(),
            (root / "config" / "secrets.bin").read_text())


OLD = ("OLD=1\n", "old cert", "old key", "old secrets")


def test_missing_certificate_is_found_before_the_service_stops(env, monkeypatch):
    cert, _ = ss.tls_paths(env)
    cert.rename(cert.with_suffix(".gone"))
    run = Fake()
    monkeypatch.setattr(ws, "status", lambda: "Service igel-mcp: RUNNING")
    with pytest.raises(ValueError, match="no certificate"):
        apply(run, cert_pem=None, key_pem=None)
    assert run.calls == [] and run.state == "RUNNING"


def test_unreadable_certificate_is_found_before_the_service_stops(env, monkeypatch):
    def broken(pem):
        raise ValueError("bad PEM")
    monkeypatch.setattr(ss, "cert_info", broken)
    run = Fake()
    with pytest.raises(ValueError, match="cannot be read"):
        apply(run)
    assert run.calls == []


def test_failed_step_puts_the_previous_configuration_back(env, monkeypatch):
    monkeypatch.setattr(ws, "status", lambda: "Service igel-mcp: RUNNING")
    run = Fake(firewall_ok=False)
    with pytest.raises(RuntimeError, match="firewall rule failed.*previous configuration was put back"):
        apply(run)
    assert old_state(env) == OLD and run.state == "RUNNING"


def test_failed_self_test_puts_the_previous_configuration_back(env, monkeypatch):
    monkeypatch.setattr(ws, "status", lambda: "Service igel-mcp: RUNNING")
    monkeypatch.setattr(ss, "probe", lambda *a, **k: ss.Result(False, "the service refused the token"))
    run = Fake()
    with pytest.raises(RuntimeError, match="self test failed.*previous configuration was put back"):
        apply(run)
    assert old_state(env) == OLD and run.state == "RUNNING"


def test_good_run_keeps_the_new_settings_without_the_test_token(env, monkeypatch):
    monkeypatch.setattr(ws, "status", lambda: "Service igel-mcp: RUNNING")
    monkeypatch.setattr(ss, "probe", lambda *a, **k: ss.Result(True, "connected"))
    run = Fake()
    done = apply(run)
    text = (env / "config" / "server.env").read_text()
    assert ENTRY in text and ss.TEST_CLIENT + ":" not in text
    assert ss.tls_paths(env)[0].read_text() == "new cert"
    assert run.state == "RUNNING" and "self test: connected" in done[-1]


def test_first_setup_failure_has_nothing_to_put_back(env, monkeypatch):
    (env / "config" / "server.env").unlink()
    monkeypatch.setattr(ws, "status", lambda: "Service igel-mcp: not installed")
    monkeypatch.setattr(ss, "probe", lambda *a, **k: ss.Result(False, "not trusted"))
    with pytest.raises(RuntimeError, match="self test failed") as err:
        apply(Fake(installed=False))
    assert "put back" not in str(err.value)
    assert ss.TEST_CLIENT + ":" not in (env / "config" / "server.env").read_text()


def test_service_state_is_shown_without_the_sc_number(monkeypatch):
    monkeypatch.setattr(ws, "_windows_only", lambda: None)
    monkeypatch.setattr(ws, "_run", lambda cmd, ok=(0,): "SERVICE_NAME: igel-mcp\n        STATE              : 4  RUNNING\n")
    assert ws.status() == "Service igel-mcp: RUNNING"
    monkeypatch.setattr(ws, "_run", lambda cmd, ok=(0,): "[SC] OpenService FAILED 1060")
    assert ws.status() == "Service igel-mcp: not installed"


def test_a_foreign_data_folder_stops_the_setup_before_anything_is_touched(env, monkeypatch):
    def refuse(root):
        raise ws.ServiceError("belongs to LAB\\eve, not to the Administrators")
    monkeypatch.setattr(ws, "check_data_root", refuse)
    run = Fake()
    with pytest.raises(ws.ServiceError, match="not to the Administrators"):
        apply(run)
    assert run.calls == [] and old_state(env) == OLD


def test_a_re_apply_secures_the_folder_of_an_older_setup(env, monkeypatch):
    monkeypatch.setattr(ws, "status", lambda: "Service igel-mcp: RUNNING")
    monkeypatch.setattr(ss, "probe", lambda *a, **k: ss.Result(True, "connected"))
    secured.clear()
    apply(Fake())
    assert secured == [env]


def test_the_admin_pcs_are_kept_in_the_settings_for_the_next_setup(env, monkeypatch):
    monkeypatch.setattr(ws, "status", lambda: "Service igel-mcp: RUNNING")
    monkeypatch.setattr(ss, "probe", lambda *a, **k: ss.Result(True, "connected"))
    apply(Fake(), remote=["10.1.0.16", "10.1.0.24"])
    assert "IGEL_MCP_HTTP_ADMIN_PCS=10.1.0.16,10.1.0.24" in (env / "config" / "server.env").read_text()
