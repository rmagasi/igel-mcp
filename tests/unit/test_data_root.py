"""The data folder of the service must belong to the Administrators (review M7)."""

import os
import subprocess

import pytest

from igel_mcp import winservice as ws

ADMINS, SYSTEM, USER = "S-1-5-32-544", "S-1-5-18", "S-1-5-21-1-2-3-1001"


def no_link(path):
    return False


def test_a_missing_folder_is_fine(tmp_path):
    ws.check_data_root(tmp_path / "igel-mcp", owner=lambda p: pytest.fail("not asked"), is_link=no_link)


@pytest.mark.parametrize("sid", [ADMINS, SYSTEM, ws.TRUSTED_OWNERS[2]])
def test_a_folder_of_a_trusted_owner_is_used(tmp_path, sid):
    ws.check_data_root(tmp_path, owner=lambda p: (sid, "x"), is_link=no_link)


def test_a_folder_prepared_by_a_standard_user_is_refused(tmp_path):
    with pytest.raises(ws.ServiceError, match=r"belongs to LAB\\eve, not to the Administrators") as e:
        ws.check_data_root(tmp_path, owner=lambda p: (USER, "LAB\\eve"), is_link=no_link)
    assert "delete the folder" in str(e.value) and "takeown" in str(e.value)
    with pytest.raises(ws.ServiceError, match=USER):                       # no name: the SID is shown
        ws.check_data_root(tmp_path, owner=lambda p: (USER, ""), is_link=no_link)


def test_a_link_is_refused_for_the_folder_and_its_subfolders(tmp_path):
    for bad in (tmp_path, tmp_path / "config", tmp_path / "tls", tmp_path / "logs"):
        with pytest.raises(ws.ServiceError, match="is a link"):
            ws.check_data_root(tmp_path, owner=lambda p: (ADMINS, ""), is_link=lambda p, bad=bad: p == bad)


def test_a_real_symlink_is_seen(tmp_path):
    target = tmp_path / "elsewhere"
    target.mkdir()
    link = tmp_path / "igel-mcp"
    link.symlink_to(target, target_is_directory=True)
    assert ws._is_link(link) and not ws._is_link(target) and not ws._is_link(tmp_path / "missing")


def test_secure_sets_the_owner_first_then_resets_what_is_below(tmp_path):
    calls = []

    def run(args):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, "", "")

    ws.secure_data_root(tmp_path, run, owner=lambda p: (ADMINS, ""))
    assert calls[0][:4] == ["icacls.exe", str(tmp_path), "/setowner", "*S-1-5-32-544"] and "/T" in calls[0]
    assert calls[1][1].endswith("*") and "/reset" in calls[1]
    assert all("/L" in c for c in calls)                         # links are changed themselves, never followed
    with pytest.raises(ws.ServiceError, match="still belongs to"):
        ws.secure_data_root(tmp_path, run, owner=lambda p: (USER, "LAB\\eve"))


def test_an_owner_that_cannot_be_read_is_refused(tmp_path):
    with pytest.raises(ws.ServiceError, match="could not be read"):
        ws.check_data_root(tmp_path, owner=lambda p: ("", ""), is_link=no_link)


@pytest.mark.skipif(os.name != "nt", reason="needs Windows")
def test_on_windows_the_owner_is_really_read_and_set(tmp_path):
    sid, name = ws._owner(tmp_path)
    assert sid.startswith("S-1-")
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "server.env").write_text("X=1")
    ws.secure_data_root(tmp_path)                       # the CI runner is an administrator
    assert ws._owner(tmp_path)[0] == ADMINS and ws._owner(tmp_path / "config" / "server.env")[0] == ADMINS
    ws.check_data_root(tmp_path)


def test_windows_powershell_does_not_inherit_the_module_path_of_powershell_7(monkeypatch):
    monkeypatch.setenv("PSModulePath", "C:\\Program Files\\PowerShell\\7\\Modules")
    monkeypatch.setenv("KEEP_ME", "1")
    env = ws.child_env(["powershell.exe", "-NoProfile", "-Command", "x"])
    assert env is not None and env.get("KEEP_ME") == "1"
    assert not [k for k in env if k.lower() == "psmodulepath"]
    assert ws.child_env(["icacls.exe", "x"]) is None and ws.child_env(["sc.exe", "query"]) is None


@pytest.mark.skipif(os.name != "nt", reason="needs Windows")
def test_on_windows_the_permission_cleanup_really_runs(tmp_path):
    # run from PowerShell 7 in the CI: without the clean module path Get-Acl does not load
    out = ws._run(ws.cleanup_acl_command(tmp_path))
    assert "could not be loaded" not in out
    assert ws._run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                    "(Get-Command Get-Acl).Name"]).strip() == "Get-Acl"
