"""Windows service commands, the parts that run anywhere."""

from pathlib import Path

import pytest

from igel_mcp import winservice as ws


def test_sc_create_runs_exe_as_virtual_account():
    args = ws.sc_create_args(r"C:\Program Files\igel-mcp\igel-mcp.exe")
    assert args[:3] == ["sc.exe", "create", "igel-mcp"]
    assert args[args.index("binPath=") + 1] == r'"C:\Program Files\igel-mcp\igel-mcp.exe" service run'
    assert args[args.index("obj=") + 1] == r"NT SERVICE\igel-mcp"
    assert args[args.index("start=") + 1] == "delayed-auto"
    assert "password=" not in args


def test_folder_permissions():
    root = Path(r"C:\ProgramData\igel-mcp")
    first, logs = ws.icacls_args(root)
    assert "/inheritance:r" in first and f"*{ws.service_sid()}:(OI)(CI)RX" in first
    assert "*S-1-5-32-544:(OI)(CI)F" in first and "*S-1-5-18:(OI)(CI)F" in first
    assert logs[1].endswith("logs") and f"*{ws.service_sid()}:(OI)(CI)M" in logs


def test_paths_follow_programdata(monkeypatch):
    monkeypatch.setenv("ProgramData", r"D:\PD")
    assert str(ws.env_file()).replace("/", "\\").endswith(r"igel-mcp\config\server.env")
    assert "PD" in str(ws.log_file())


def test_needs_the_packaged_exe(monkeypatch):
    monkeypatch.setattr(ws.os, "name", "nt")
    monkeypatch.delattr(ws.sys, "frozen", raising=False)
    with pytest.raises(ws.ServiceError, match="packaged igel-mcp.exe"):
        ws.install()


def test_windows_only(monkeypatch):
    monkeypatch.setattr(ws.os, "name", "posix")
    with pytest.raises(ws.ServiceError, match="Windows only"):
        ws.status()


def test_cli_reports_service_errors(monkeypatch, capsys):
    import igel_mcp.server as s

    monkeypatch.setattr(ws.os, "name", "posix")
    with pytest.raises(SystemExit) as exit_:
        s.main(["service", "status"])
    assert exit_.value.code == 2 and "Windows only" in capsys.readouterr().err


def test_service_sid_format():
    sid = ws.service_sid()
    assert sid.startswith("S-1-5-80-") and len(sid.split("-")) == 9
    # known value for a well-known service, from 'sc showsid trustedinstaller'
    assert ws.service_sid("TrustedInstaller") == \
        "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464"


def test_acl_cleanup_keeps_only_three_sids():
    cmd = ws.cleanup_acl_command(Path(r"C:\ProgramData\igel-mcp"))
    script = cmd[-1]
    assert "'S-1-5-32-544'" in script and "'S-1-5-18'" in script and ws.service_sid() in script
    assert "Translate([Security.Principal.SecurityIdentifier])" in script
