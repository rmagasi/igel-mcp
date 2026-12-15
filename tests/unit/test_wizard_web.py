"""The Api behind the WebView2 wizard page (no window needed)."""

import json

import pytest

from igel_mcp import credstore as cs
from igel_mcp import setupcore as sc
from igel_mcp import wizard_web as ww


@pytest.fixture(autouse=True)
def _setup_log_in_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))


def _apps_in(tmp_path, monkeypatch):
    """Every AI app config under tmp_path, nothing from the real profile."""
    from igel_mcp import aiclients as ai
    monkeypatch.setattr(ai, "CLIENTS", [
        ai.Client(c.id, c.name, c.note, (lambda p=tmp_path / f"{c.id}.{c.kind}": [p]),
                  lambda: False, c.kind, c.entry) for c in ai.CLIENTS])
    return ai


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(sc, "find_existing_settings", lambda: None)
    monkeypatch.setattr(sc, "default_settings_path", lambda: tmp_path / "igel-mcp.env")
    _apps_in(tmp_path, monkeypatch)
    store = cs.MemoryStore()
    store.set("IGEL_MCP_IMI_PASSWORD", "stored-imi")
    return ww.Api(store=store)


def test_ui_files_ship_with_the_package():
    for name in ("index.html", "wizard.js", "wizard.css", "fluent-ui.js"):
        assert (ww.UI_DIR / name).is_file()


def test_state_never_contains_secrets(api):
    st = api.state()
    assert st["stored"]["IGEL_MCP_IMI_PASSWORD"] is True and "stored-imi" not in json.dumps(st)
    assert st["source"] == "mssql" and st["settings_path"].endswith("igel-mcp.env")


def test_generated_password_stays_on_python_side(api, monkeypatch):
    monkeypatch.setattr(sc, "create_mssql_login", lambda v, u, p, pw, login: sc.Result(True, "login created"))
    monkeypatch.setattr(sc, "mssql_login_exists", lambda v, u, p, login: False)
    r = api.create_login({"IGEL_MCP_DB_NAME": "umsdb"}, "", "")
    assert r["ok"] and "new password stored" in r["message"] and "IGEL_MCP_DB_PASSWORD" not in r["message"]
    stored_now = api._store.get("IGEL_MCP_DB_PASSWORD")        # stored at once, not only at Finish
    assert stored_now and len(stored_now) == 28
    secrets = api._secrets({"IGEL_MCP_DB_PASSWORD": "", "IGEL_MCP_IMI_PASSWORD": ""})
    assert len(secrets["IGEL_MCP_DB_PASSWORD"]) == 28 and secrets["IGEL_MCP_IMI_PASSWORD"] == "stored-imi"


def test_finish_writes_and_trusts_certificate(api, tmp_path):
    api._offered_cert = "-----BEGIN CERTIFICATE-----\nMIIB\n-----END CERTIFICATE-----\n"
    assert api.trust_certificate(True, str(tmp_path / "igel-mcp.env"))["ok"]
    values = {"IGEL_MCP_IMI_URL": "https://ums01:8443", "IGEL_MCP_IMI_USER": "mcp-readonly"}
    r = api.finish(values, {"IGEL_MCP_IMI_PASSWORD": "new-imi"}, str(tmp_path / "igel-mcp.env"),
                   {"claude": str(tmp_path / "claude.json")})
    assert r["ok"], r
    settings = sc.read_settings(tmp_path / "igel-mcp.env")
    assert settings["IGEL_MCP_IMI_CA_FILE"].endswith("ums-web-ca.pem")
    assert (tmp_path / "ums-web-ca.pem").read_text("ascii").startswith("-----BEGIN")
    assert api._store.get("IGEL_MCP_IMI_PASSWORD") == "new-imi"
    assert "igel" in json.loads((tmp_path / "claude.json").read_text("utf-8"))["mcpServers"]


def test_rejected_certificate_is_not_used(api, tmp_path):
    api._offered_cert = "PEM"
    api.trust_certificate(False, "")
    lines = api.summary({"IGEL_MCP_IMI_URL": "https://x:8443"}, {}, str(tmp_path / "s.env"), None)["lines"]
    assert not any(l.startswith("Trusted UMS certificate") for l in lines)


@pytest.fixture
def loose(tmp_path, monkeypatch):
    """An earlier setup left igel-mcp.env and its certificate loose in the user folder."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", home.as_posix())
    monkeypatch.setenv("USERPROFILE", str(home))
    (home / "ums-web-ca.pem").write_text("PEM", "ascii")
    old = home / "igel-mcp.env"
    old.write_text(f"IGEL_MCP_IMI_URL=https://ums01:8443\nIGEL_MCP_IMI_CA_FILE={home / 'ums-web-ca.pem'}\n", "utf-8")
    new = home / "AppData" / "igel-mcp" / "igel-mcp.env"
    monkeypatch.setattr(sc, "find_existing_settings", lambda: old)
    monkeypatch.setattr(sc, "default_settings_path", lambda: new)
    _apps_in(tmp_path, monkeypatch)
    return ww.Api(store=cs.MemoryStore()), old, new, tmp_path / "claude.json"


def test_loose_settings_file_moves_into_a_folder(loose):
    api, old, new, claude = loose
    st = api.state()
    assert st["settings_path"] == str(new) and st["settings_from"] == str(old)
    assert st["values"]["IGEL_MCP_IMI_URL"] == "https://ums01:8443"     # values read from the old file
    values = {"IGEL_MCP_IMI_URL": "https://ums01:8443", "IGEL_MCP_IMI_USER": "mcp-readonly"}
    assert any("moved here and removed" in l for l in api.summary(values, {}, str(new), {"claude": str(claude)})["lines"])
    r = api.finish(values, {}, str(new), {"claude": str(claude)})
    assert r["ok"], r
    assert not old.exists() and not (old.parent / "ums-web-ca.pem").exists()
    settings = sc.read_settings(new)
    assert settings["IGEL_MCP_IMI_CA_FILE"] == str(new.parent / "ums-web-ca.pem")
    assert (new.parent / "ums-web-ca.pem").read_text("ascii") == "PEM"
    args = json.loads(claude.read_text("utf-8"))["mcpServers"]["igel"]["args"]
    assert args == ["--env-file", str(new)]


def test_old_settings_file_stays_while_an_app_still_uses_it(loose):
    api, old, new, claude = loose
    claude.write_text(json.dumps({"mcpServers": {"igel": {"command": "x", "args": ["--env-file", str(old)]}}}), "utf-8")
    values = {"IGEL_MCP_IMI_URL": "https://ums01:8443"}
    assert any("Claude Desktop still uses it" in l for l in api.summary(values, {}, str(new), {})["lines"])
    r = api.finish(values, {}, str(new), {"copilot": str(claude.with_name("copilot.json"))})
    assert r["ok"] and old.exists() and new.exists() and (old.parent / "ums-web-ca.pem").exists()
    assert sc.read_settings(new)["IGEL_MCP_IMI_CA_FILE"] == str(new.parent / "ums-web-ca.pem")


def test_no_app_pointing_at_old_file_means_it_is_removed(loose):
    api, old, new, _ = loose
    assert api.finish({"IGEL_MCP_IMI_URL": "https://ums01:8443"}, {}, str(new), {})["ok"]
    assert not old.exists() and new.exists()


def test_state_lists_the_ai_apps(api):
    ids = [a["id"] for a in api.state()["apps"]]
    assert ids == ["claude", "chatgpt", "copilot", "gemini"]
    assert "igel" in api.entry("chatgpt", "C:/x/igel-mcp.env")["text"]


def test_settings_file_in_a_folder_stays_where_it_is(tmp_path):
    existing = tmp_path / "cfg" / "igel-mcp.env"
    assert sc.proposed_settings_path(existing) == existing
    assert sc.proposed_settings_path(None) == sc.default_settings_path()


def test_client_file_import_writes_connect_settings(api, tmp_path, monkeypatch):
    from igel_mcp import serversetup as ss
    cf = tmp_path / "pc1.igelmcp"
    cf.write_text(ss.client_file("https://ums01:8765/mcp", "igmcp_secret", "full", "-----BEGIN CERTIFICATE-----\nX\n", "pc1"), "utf-8")
    monkeypatch.setattr(api, "browse", lambda kind, current, save=False: str(cf))
    r = api.remote_import()
    assert r["ok"] and r["url"] == "https://ums01:8765/mcp" and "igmcp_secret" not in json.dumps(r)
    claude = tmp_path / "claude.json"
    out = api.finish({"IGEL_MCP_CONNECT_URL": r["url"]}, {"IGEL_MCP_CONNECT_TOKEN": ""},
                     str(tmp_path / "igel-mcp.env"), {"claude": str(claude)})
    assert out["ok"], out
    settings = sc.read_settings(tmp_path / "igel-mcp.env")
    assert settings["IGEL_MCP_CONNECT_URL"] == "https://ums01:8765/mcp"
    assert settings["IGEL_MCP_CONNECT_CA_FILE"].endswith("igel-mcp-server-ca.pem")
    assert "igmcp_secret" not in (tmp_path / "igel-mcp.env").read_text("utf-8")
    assert api._store.get("IGEL_MCP_CONNECT_TOKEN") == "igmcp_secret" and not cf.exists()
    assert json.loads(claude.read_text("utf-8"))["mcpServers"]["igel"]["args"][-1] == "connect"


def test_server_clients_and_summary(tmp_path, monkeypatch):
    from igel_mcp import serversetup as ss
    monkeypatch.setattr(ss.ws, "data_root", lambda: tmp_path / "pd")
    monkeypatch.setattr(ss, "is_admin", lambda: False)
    a = ww.Api(store=cs.MemoryStore(), role="local")
    a._tls = ss.self_signed(["ums01.example.local"])
    r = a.client_add("pc-anna", False, "ums01.example.local", "8765")
    assert r["ok"] and r["clients"] == [{"name": "pc-anna", "mode": "full", "isNew": True, "until": "", "expired": False}]
    assert not a.client_add("PC-anna", False, "ums01.example.local", "8765")["ok"]
    saved = tmp_path / "pc-anna.igelmcp"
    monkeypatch.setattr(a, "browse", lambda kind, current, save=False: str(saved))
    r = a.client_save("pc-anna")
    assert r["ok"] and len(r["passphrase"]) == 19 and r["passphrase"] not in r["message"]
    assert "igmcp_" not in saved.read_text("utf-8")          # the token is not in the file in plain
    data = ss.read_client_file(saved.read_text("utf-8"), r["passphrase"])
    assert data["url"] == "https://ums01.example.local:8765/mcp" and data["ca_pem"].startswith("-----BEGIN")
    monkeypatch.setattr(ww, "_service_state", lambda: "")
    lines = a.server_summary({"IGEL_MCP_DB_TYPE": "mssql"}, {}, "8765", "ums01.example.local", "10.1.0.16")["lines"]
    assert any("pc-anna (full)" in l for l in lines) and any("TCP 8765 from 10.1.0.16" in l for l in lines)
    assert a.client_remove("pc-anna")["clients"] == []


def test_every_file_filter_passes_pywebview():
    """pywebview raises on a filter it cannot parse and the dialog never opens
    (found in the lab: '*.igel-mcp'). Same pattern as webview.util.parse_file_type."""
    import re
    pattern = r'^([\w ]+)\((\*(?:\.(?:\w+|\*))*(?:;\*(?:\.(?:\w+|\*))*)*)\)$'
    for kind, filters in ww.FILE_TYPES.items():
        for f in filters:
            assert re.search(pattern, f), (kind, f)


def test_finish_writes_a_setup_log_without_secrets(api, tmp_path):
    r = api.finish({"IGEL_MCP_IMI_URL": "https://ums01:8443", "IGEL_MCP_IMI_USER": "mcp-readonly"},
                   {"IGEL_MCP_IMI_PASSWORD": "Very-Secret-1"}, str(tmp_path / "igel-mcp.env"), {})
    assert r["ok"] and r["log"].endswith("setup.log")
    text = open(r["log"], encoding="utf-8").read()
    assert "setup: done" in text and "Very-Secret-1" not in text


def test_service_and_ai_apps_get_igel_mcp_exe_not_the_wizard():
    from igel_mcp import winservice as ws
    assert ws.program("C:/Program Files/igel-mcp/igel-mcp-configure.exe").endswith("igel-mcp.exe")
    assert ws.program("C:/Program Files/igel-mcp/igel-mcp.exe").endswith("igel-mcp.exe")
    assert ws.sc_config_args("C:/x/igel-mcp.exe")[-1] == '"C:/x/igel-mcp.exe" service run'


def test_existing_login_needs_a_confirmation(api, monkeypatch):
    created = []
    monkeypatch.setattr(sc, "login_name", lambda host=None: "mcp_reader_pc01")
    monkeypatch.setattr(sc, "mssql_login_exists", lambda v, u, p, login: True)
    monkeypatch.setattr(sc, "create_mssql_login",
                        lambda v, u, p, pw, login: created.append(login) or sc.Result(True, "renewed"))
    r = api.create_login({"IGEL_MCP_DB_NAME": "umsdb"}, "", "")
    assert not r["ok"] and r["exists"] and not created
    assert "mcp_reader_pc01 exists already" in r["message"] and "no other igel-mcp" in r["message"]
    done = api.create_login({"IGEL_MCP_DB_NAME": "umsdb"}, "", "", True)
    assert done["ok"] and done["login"] == "mcp_reader_pc01" and created == ["mcp_reader_pc01"]


def test_each_pc_gets_its_own_login(api, monkeypatch):
    monkeypatch.setattr(sc, "login_name", lambda host=None: "mcp_reader_pc01")
    asked = []
    monkeypatch.setattr(sc, "mssql_login_exists", lambda v, u, p, login: asked.append(login) or False)
    monkeypatch.setattr(sc, "create_mssql_login", lambda v, u, p, pw, login: sc.Result(True, f"{login}: created"))
    # the shared name of earlier versions is not reused
    r = api.create_login({"IGEL_MCP_DB_NAME": "umsdb", "IGEL_MCP_DB_USER": "mcp_reader"}, "", "")
    assert r["ok"] and r["login"] == "mcp_reader_pc01" and asked == ["mcp_reader_pc01"]
    # a per-PC login that is set already is kept, also when the PC was renamed since
    assert api.db_login({"IGEL_MCP_DB_USER": "mcp_reader_oldname"}) == "mcp_reader_oldname"
    assert api.db_login({"IGEL_MCP_DB_USER": "mcp_reader_x; DROP"}) == "mcp_reader_pc01"
    assert api.db_login({"IGEL_MCP_DB_USER": "someone"}) == "mcp_reader_pc01"
    assert api.state()["db_login"] == "mcp_reader_pc01"


def test_import_of_a_protected_client_file_asks_for_the_passphrase(api, tmp_path, monkeypatch):
    from igel_mcp import serversetup as ss
    p = ss.new_passphrase()
    cf = tmp_path / "pc1.igelmcp"
    cf.write_text(ss.client_file("https://ums01:8765/mcp", "igmcp_secret", "full", "", "pc1", p), "utf-8")
    monkeypatch.setattr(api, "browse", lambda kind, current, save=False: str(cf))
    r = api.remote_import()
    assert not r["ok"] and r["need_passphrase"] and "passphrase" in r["message"]
    r = api.remote_import("AAAA-AAAA-AAAA-AAAA")
    assert not r["ok"] and "wrong passphrase" in r["message"] and not r.get("need_passphrase")
    r = api.remote_import(p.lower())
    assert r["ok"] and r["url"] == "https://ums01:8765/mcp" and "igmcp_secret" not in json.dumps(r)


def test_copy_passphrase_uses_the_one_saved_last_and_never_returns_it(api, monkeypatch):
    from igel_mcp import wizard_web as ww
    assert not api.copy_passphrase()["ok"]                # nothing saved yet
    got = []
    monkeypatch.setattr(ww, "_to_clipboard", got.append)
    api._last_passphrase = "AAAA-BBBB-CCCC-DDDD"
    r = api.copy_passphrase()
    assert r["ok"] and got == ["AAAA-BBBB-CCCC-DDDD"] and "AAAA" not in json.dumps(r)

    def broken(text):
        raise OSError("no clipboard")
    monkeypatch.setattr(ww, "_to_clipboard", broken)
    r = api.copy_passphrase()
    assert not r["ok"] and "Ctrl+C" in r["message"]


def test_wizard_started_with_a_client_file_imports_it_without_a_file_dialog(tmp_path, monkeypatch):
    from igel_mcp import serversetup as ss
    from igel_mcp import wizard_web as ww
    p = ss.new_passphrase()
    cf = tmp_path / "pc1.igelmcp"
    cf.write_text(ss.client_file("https://ums01:8765/mcp", "igmcp_secret", "full", "", "pc1", p), "utf-8")
    monkeypatch.setattr(ww.sc, "find_existing_settings", lambda: None)
    api = ww.Api(store=None, open_file=str(cf))

    def no_dialog(*a, **k):
        raise AssertionError("no file dialog expected")
    monkeypatch.setattr(api, "browse", no_dialog)
    state = api.state()
    assert state["open_file"] == "pc1.igelmcp" and state["configured"] is False
    assert api.remote_import()["need_passphrase"]
    assert api.remote_import(p)["ok"]
    other = tmp_path / "pc2.igelmcp"
    other.write_text(ss.client_file("https://ums02:8765/mcp", "igmcp_other", "full", "", "pc2"), "utf-8")
    monkeypatch.setattr(api, "browse", lambda kind, current, save=False: str(other))
    assert api.remote_import("", True)["url"] == "https://ums02:8765/mcp"      # Another file...


def test_a_missing_file_on_the_command_line_is_ignored(tmp_path, monkeypatch):
    from igel_mcp import wizard_web as ww
    monkeypatch.setattr(ww.sc, "find_existing_settings", lambda: None)
    assert ww.Api(store=None, open_file=str(tmp_path / "gone.igelmcp")).state()["open_file"] == ""


def test_failed_database_test_points_to_server_mode(api, monkeypatch):
    from igel_mcp import serversetup as ss
    from igel_mcp import setupcore as sc
    from igel_mcp import wizard_web as ww
    monkeypatch.setattr(sc, "test_database", lambda v, s: sc.Result(False, "no answer from 10.0.0.5:1433"))
    monkeypatch.setattr(sc, "ums_installed_here", lambda: False)
    asked = []
    monkeypatch.setattr(ss, "runs_server_mode", lambda host: asked.append(host) or True)
    r = api.test_database({"IGEL_MCP_DB_HOST": "10.0.0.5", "IGEL_MCP_DB_TYPE": "mssql"}, {})
    assert not r["ok"] and r["server_mode"] and asked == ["10.0.0.5"]
    assert "From an igel-mcp server" in r["message"] and r["message"].startswith("no answer")
    monkeypatch.setattr(ss, "runs_server_mode", lambda host: False)
    r = api.test_database({"IGEL_MCP_DB_HOST": "10.0.0.5", "IGEL_MCP_DB_TYPE": "mssql"}, {})
    assert "server_mode" not in r and "igel-mcp server" not in r["message"]
    # a working connection is never probed
    monkeypatch.setattr(sc, "test_database", lambda v, s: sc.Result(True, "ok"))
    monkeypatch.setattr(ss, "runs_server_mode", lambda host: (_ for _ in ()).throw(AssertionError))
    assert api.test_database({"IGEL_MCP_DB_HOST": "10.0.0.5"}, {})["ok"]


# -- igel-mcp client import (clientimport.py) ------------------------------------------

def _client_file(tmp_path, mode="full", passphrase=None):
    from igel_mcp import serversetup as ss
    passphrase = passphrase or ss.new_passphrase()
    cf = tmp_path / "pc1.igelmcp"
    cf.write_text(ss.client_file("https://ums01:8765/mcp", "igmcp_secret", mode, "", "pc1", passphrase), "utf-8")
    return cf, passphrase


def _import_api(tmp_path, monkeypatch, cf):
    monkeypatch.setattr(sc, "find_existing_settings", lambda: None)
    monkeypatch.setattr(sc, "default_settings_path", lambda: tmp_path / "igel-mcp.env")
    _apps_in(tmp_path, monkeypatch)
    api = ww.Api(store=cs.MemoryStore(), open_file=str(cf))
    monkeypatch.setattr(api, "remote_test", lambda v, s: {"ok": True, "message": "connected to igel-mcp"})
    return api


def test_client_import_does_what_the_wizard_does(tmp_path, monkeypatch):
    from igel_mcp import clientimport as ci
    cf, p = _client_file(tmp_path)
    api = _import_api(tmp_path, monkeypatch, cf)
    done = ci.run(str(cf), p, apps="none", api=api)
    assert done[0] == "connected to igel-mcp" and "igmcp_secret" not in "\n".join(done)
    assert api._store.get("IGEL_MCP_CONNECT_TOKEN") == "igmcp_secret"
    assert "IGEL_MCP_CONNECT_URL=https://ums01:8765/mcp" in (tmp_path / "igel-mcp.env").read_text()
    assert "igmcp_secret" not in (tmp_path / "igel-mcp.env").read_text()
    assert not cf.exists()                                   # the file is deleted after the import


def test_client_import_fails_without_changing_anything(tmp_path, monkeypatch):
    from igel_mcp import clientimport as ci
    cf, p = _client_file(tmp_path)
    api = _import_api(tmp_path, monkeypatch, cf)
    with pytest.raises(ci.ImportFailed, match="IGEL_MCP_CLIENT_PASSPHRASE"):
        ci.run(str(cf), "", api=api)
    with pytest.raises(ci.ImportFailed, match="wrong passphrase"):
        ci.run(str(cf), "AAAA-AAAA-AAAA-AAAA", api=api)
    monkeypatch.setattr(api, "remote_test", lambda v, s: {"ok": False, "message": "the server refused the token"})
    with pytest.raises(ci.ImportFailed, match="nothing was changed"):
        ci.run(str(cf), p, apps="none", api=api)
    assert cf.exists() and not (tmp_path / "igel-mcp.env").exists()
    assert not api._store.get("IGEL_MCP_CONNECT_TOKEN")
    with pytest.raises(ci.ImportFailed, match="not found"):
        ci.run(str(tmp_path / "gone.igelmcp"), p)
    with pytest.raises(ci.ImportFailed, match="unknown AI app"):
        ci.run(str(cf), p, apps="notepad", api=api)


def test_client_import_of_a_permission_bound_client_needs_the_ums_account(tmp_path, monkeypatch):
    from igel_mcp import clientimport as ci
    cf, p = _client_file(tmp_path, mode="imi")
    api = _import_api(tmp_path, monkeypatch, cf)
    with pytest.raises(ci.ImportFailed, match="permission-bound"):
        ci.run(str(cf), p, apps="none", api=api)
    ci.run(str(cf), p, apps="none", ums_user="anna", ums_password="pw-anna", api=api)
    assert api._store.get("IGEL_MCP_CONNECT_UMS_PASSWORD") == "pw-anna"
    assert "IGEL_MCP_CONNECT_UMS_USER=anna" in (tmp_path / "igel-mcp.env").read_text()


def test_client_import_app_choice_and_passphrase_sources():
    import io
    from igel_mcp import clientimport as ci
    apps = [{"id": "claude", "name": "Claude Desktop", "path": "C:/c.json", "detected": True},
            {"id": "gemini", "name": "Gemini CLI", "path": "C:/g.json", "detected": False}]
    assert ci.choose_apps("found", apps) == {"claude": "C:/c.json"}
    assert ci.choose_apps("none", apps) == {}
    assert ci.choose_apps("gemini, claude", apps) == {"gemini": "C:/g.json", "claude": "C:/c.json"}
    assert ci.passphrase_from({ci.PASSPHRASE_ENV: " K7QM "}, io.StringIO("other\n")) == "K7QM"
    assert ci.passphrase_from({}, io.StringIO("from-stdin\n")) == "from-stdin"
    assert ci.passphrase_from({}, None, lambda prompt: " typed ") == "typed"
    assert ci.passphrase_from({}) == ""


def test_client_import_command_needs_the_risk_flag_and_takes_no_passphrase_argument(capsys):
    import igel_mcp.server as srv
    monkey_argv = ["igel-mcp", "client", "import", "x.igelmcp"]
    import sys as _sys
    old = _sys.argv
    _sys.argv = monkey_argv
    try:
        with pytest.raises(SystemExit) as e:
            srv.main()
        assert e.value.code == 2 and "--accept-risk" in capsys.readouterr().err
        _sys.argv = monkey_argv + ["--accept-risk", "--passphrase", "K7QM"]
        with pytest.raises(SystemExit) as e:
            srv.main()
        assert e.value.code == 2          # argparse: no such option
    finally:
        _sys.argv = old


def test_wizard_shows_the_build_number_of_a_test_build(api, monkeypatch):
    from igel_mcp import __version__, _build
    assert api.state()["version"] == __version__            # source tree and releases
    monkeypatch.setattr(_build, "BUILD", "47")
    assert api.state()["version"] == f"{__version__} (build 47)"


def test_first_page_says_what_is_already_set_up(tmp_path, monkeypatch):
    monkeypatch.setattr(sc, "ums_installed_here", lambda: False)
    monkeypatch.setattr(sc, "default_settings_path", lambda: tmp_path / "igel-mcp.env")
    _apps_in(tmp_path, monkeypatch)

    def state_for(text):
        env = tmp_path / "igel-mcp.env"
        if text is None:
            monkeypatch.setattr(sc, "find_existing_settings", lambda: None)
        else:
            env.write_text(text, "utf-8")
            monkeypatch.setattr(sc, "find_existing_settings", lambda: env)
        return ww.Api(store=cs.MemoryStore()).state()

    assert state_for(None)["configured_as"] == ""                       # a new PC: no card
    s = state_for("IGEL_MCP_CONNECT_URL=https://ums01:8765/mcp\n")
    assert s["configured_as"] == "This PC is a client of the igel-mcp server https://ums01:8765/mcp."
    s = state_for("IGEL_MCP_DB_TYPE=mssql\nIGEL_MCP_DB_HOST=sql01\nIGEL_MCP_IMI_URL=https://ums01:8443\n")
    assert s["configured_as"] == "This PC reads the UMS database on sql01 and the IMI at https://ums01:8443 directly."
    monkeypatch.setattr(sc, "ums_installed_here", lambda: True)
    monkeypatch.setattr(ww, "_service_state", lambda: "RUNNING")
    assert state_for(None)["configured_as"].startswith("Server mode:")


def test_a_client_can_get_an_end_date_in_the_wizard(api):
    import datetime as dt
    assert not api.client_add("pc1", False, "ums01", "8765", "0")["ok"]
    assert not api.client_add("pc1", False, "ums01", "8765", "soon")["ok"]
    r = api.client_add("pc1", False, "ums01", "8765", "30")
    until = (dt.date.today() + dt.timedelta(days=30)).isoformat()
    assert r["ok"] and r["clients"][-1]["until"] == until and r["clients"][-1]["expired"] is False
    assert api._clients[-1]["entry"].endswith(f":until={until}")
    r = api.client_add("pc2", True, "ums01", "8765", "")
    assert r["clients"][-1]["until"] == "" and api._clients[-1]["entry"].endswith(":imi")
    api._clients.append({"name": "old", "mode": "full", "entry": "x", "isNew": False, "until": "2020-01-01"})
    assert api._client_list()[-1]["expired"] is True


def test_errors_meant_for_the_admin_are_shown_without_a_class_name():
    from igel_mcp import winservice as ws
    assert ww._problem(ws.ServiceError("the folder belongs to someone else")) == "the folder belongs to someone else"
    assert ww._problem(ValueError("no certificate")) == "no certificate"
    assert ww._problem(KeyError("x")) == "KeyError: 'x'"                 # unexpected: the type helps
    assert ww._problem(PermissionError("denied")).startswith("PermissionError")
    assert ww._problem(RuntimeError("")) == "RuntimeError: "


def test_admin_pcs_come_from_the_settings_when_the_firewall_rule_is_gone(api, monkeypatch):
    from igel_mcp import serversetup as ss
    api._server = {ss.ADMIN_PCS_KEY: "10.1.0.16,10.1.0.24", "IGEL_MCP_HTTP_PORT": "8765"}
    monkeypatch.setattr(ww, "_firewall_remote", lambda: "")
    assert api._admin_pcs() == "10.1.0.16, 10.1.0.24"
    monkeypatch.setattr(ww, "_firewall_remote", lambda: "10.0.0.1")          # the rule wins when it is there
    assert api._admin_pcs() == "10.0.0.1"


# -- ported from the IMI-only tree: undo for the AI apps, settings preview, login history ------

def test_remove_apps_takes_the_entry_out_and_keeps_the_rest(api, tmp_path):
    cfg = tmp_path / "claude.json"
    cfg.write_text(json.dumps({"mcpServers": {
        "igel": {"command": "C:/Program Files/igel-mcp/igel-mcp.exe", "args": []}, "other": {"command": "x"}}}), "utf-8")
    r = api.remove_apps({"claude": str(cfg), "gemini": ""})
    assert r["ok"] and "entry removed" in r["message"] and "switched off" in r["message"]
    assert json.loads(cfg.read_text("utf-8")) == {"mcpServers": {"other": {"command": "x"}}}
    r = api.remove_apps({"claude": str(cfg)})
    assert r["ok"] and "nothing changed" in r["message"]


def test_settings_preview_shows_the_file_without_secrets(api, tmp_path):
    r = api.settings_preview({"IGEL_MCP_DB_TYPE": "mssql", "IGEL_MCP_DB_HOST": "sql01",
                              "IGEL_MCP_DB_PASSWORD": "never-shown", "IGEL_MCP_ENABLE_TOOLS": ""},
                             str(tmp_path / "igel-mcp.env"))
    assert r["ok"] and "IGEL_MCP_DB_HOST=sql01" in r["text"]
    assert "never-shown" not in r["text"] and "IGEL_MCP_ENABLE_TOOLS" not in r["text"]
    r = api.settings_preview({"IGEL_MCP_CONNECT_URL": "https://ums01:8765/mcp"}, str(tmp_path / "igel-mcp.env"))
    assert "IGEL_MCP_CONNECT_URL=https://ums01:8765/mcp" in r["text"]


def test_login_history_switch_keeps_other_enabled_tools():
    assert ww.enable_tools("", False) == ""
    assert ww.enable_tools("", True) == "ums_login_history,imi_login_history"
    assert ww.enable_tools("x_tool, ums_login_history", False) == "x_tool"
    assert ww.enable_tools("x_tool;imi_login_history", True) == "x_tool,ums_login_history,imi_login_history"
