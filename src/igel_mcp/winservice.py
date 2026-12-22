"""Windows service for server mode.

'igel-mcp service install' registers the packaged igel-mcp.exe as the service
igel-mcp, running as the virtual account NT SERVICE\\igel-mcp: Windows manages
it, no password, no extra local user, no batch logon right. Delayed automatic
start (the UMS database, SQL Server for example, often starts late), restart on
failure. Settings in %ProgramData%\\igel-mcp\\config\\server.env, log in
logs\\igel-mcp.log, TLS files in tls.

The service runs 'igel-mcp.exe service run', which hands control to the
Windows service manager (pywin32) and runs server mode until the service stops.
Service management uses sc.exe and icacls.exe, both part of Windows.
"""

from __future__ import annotations

import hashlib
import os
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

SERVICE_NAME = "igel-mcp"
DISPLAY_NAME = "igel-mcp (IGEL UMS MCP server)"
DESCRIPTION = ("Read-only MCP server for the IGEL UMS, server mode over HTTPS. "
               "Settings in %ProgramData%\\igel-mcp\\config\\server.env.")
ACCOUNT = "NT SERVICE\\" + SERVICE_NAME
ADMINS, SYSTEM = "*S-1-5-32-544", "*S-1-5-18"


def service_sid(name: str = SERVICE_NAME) -> str:
    """SID of NT SERVICE\\<name>: S-1-5-80 plus the SHA-1 of the upper-case name
    in UTF-16LE as five little-endian numbers. Language-independent, unlike
    account names in icacls output."""
    digest = hashlib.sha1(name.upper().encode("utf-16-le")).digest()
    return "S-1-5-80-" + "-".join(str(n) for n in struct.unpack("<5I", digest))


class ServiceError(RuntimeError):
    """A service command failed. The message is safe to show."""


def data_root() -> Path:
    return Path(os.environ.get("ProgramData", "C:\\ProgramData")) / SERVICE_NAME


def env_file() -> Path:
    return data_root() / "config" / "server.env"


def log_file() -> Path:
    return data_root() / "logs" / "igel-mcp.log"


def _windows_only() -> None:
    if os.name != "nt":
        raise ServiceError("the Windows service exists on Windows only, use systemd on Linux")


def program(executable: str | None = None) -> str:
    """igel-mcp.exe of this installation. The setup wizard runs as
    igel-mcp-configure.exe next to it: the service and the AI apps must get
    igel-mcp.exe, the wizard would only open its window (found in the lab)."""
    exe = Path(executable or sys.executable)
    if exe.stem.lower() == "igel-mcp-configure":
        console = exe.with_name("igel-mcp" + exe.suffix)
        if console.is_file() or executable is not None:
            return str(console)
    return str(exe)


def _exe() -> str:
    if not getattr(sys, "frozen", False):
        raise ServiceError("the service needs the packaged igel-mcp.exe from the Windows ZIP. "
                           "A Python install runs server mode in the foreground ('igel-mcp serve')")
    return program()


def sc_config_args(exe: str) -> list[str]:
    """Point an existing service at this installation's igel-mcp.exe."""
    return ["sc.exe", "config", SERVICE_NAME, "binPath=", f'"{exe}" service run']


def child_env(args: list[str]) -> dict[str, str] | None:
    """Environment for a child process. Windows PowerShell started from
    PowerShell 7 inherits its module path and then cannot load its own
    modules (Get-Acl fails without an error code), so powershell.exe gets the
    environment without PSModulePath and builds its own."""
    if Path(args[0]).name.lower() != "powershell.exe":
        return None
    return {k: v for k, v in os.environ.items() if k.lower() != "psmodulepath"}


def _run(args: list[str], ok: tuple[int, ...] = (0,)) -> str:
    r = subprocess.run(args, capture_output=True, text=True, env=child_env(args))
    if r.returncode not in ok:
        text = (r.stdout + r.stderr).strip().splitlines()
        raise ServiceError(f"{args[0]} {args[1]} failed ({r.returncode}): {text[-1] if text else ''}")
    return r.stdout


def sc_create_args(exe: str) -> list[str]:
    """The sc.exe call that registers the service (tested without Windows)."""
    return ["sc.exe", "create", SERVICE_NAME, "binPath=", f'"{exe}" service run',
            "start=", "delayed-auto", "obj=", ACCOUNT, "DisplayName=", DISPLAY_NAME]


def icacls_args(root: Path) -> list[list[str]]:
    """Administrators and SYSTEM full, the service account read, logs modify."""
    sid = "*" + service_sid()
    return [["icacls.exe", str(root), "/inheritance:r", "/grant:r", f"{ADMINS}:(OI)(CI)F",
             f"{SYSTEM}:(OI)(CI)F", f"{sid}:(OI)(CI)RX"],
            ["icacls.exe", str(root / "logs"), "/grant", f"{sid}:(OI)(CI)M"]]


#: owners a data folder may have: Administrators, SYSTEM, TrustedInstaller
TRUSTED_OWNERS = ("S-1-5-32-544", "S-1-5-18",
                  "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464")
SUBFOLDERS = ("config", "tls", "logs")


def _owner(path: Path) -> tuple[str, str]:
    """(SID, account name) of the owner. Read through the Windows API (pywin32,
    part of the Windows install): a powershell.exe child with Get-Acl fails
    when it is started from PowerShell 7, which a CI run on Windows showed."""
    import win32security

    sd = win32security.GetFileSecurity(str(path), win32security.OWNER_SECURITY_INFORMATION)
    sid = sd.GetSecurityDescriptorOwner()
    try:
        account, domain, _ = win32security.LookupAccountSid(None, sid)
        name = f"{domain}\\{account}" if domain else account
    except Exception:
        name = ""
    return win32security.ConvertSidToStringSid(sid), name


def _is_link(path: Path) -> bool:
    """A symbolic link or junction: the folder would really be somewhere else."""
    try:
        attrs = getattr(os.lstat(path), "st_file_attributes", 0)
    except OSError:
        return False
    return path.is_symlink() or bool(attrs & 0x400)       # FILE_ATTRIBUTE_REPARSE_POINT


def check_data_root(root: Path | None = None, owner: Any = None, is_link: Any = None) -> None:
    """Refuse a data folder somebody else prepared (review M7). Every user may
    create folders in %ProgramData%, and the owner of a folder can always
    change its permissions later, so a folder made by a standard user before
    the setup would let that user read the service's secrets. Raises
    ServiceError with what to do. Nothing to check when the folder is not
    there yet: the setup then creates it as administrator."""
    if owner is None and os.name != "nt":
        return
    root = root or data_root()
    owner, is_link = owner or _owner, is_link or _is_link
    for path in (root, *(root / sub for sub in SUBFOLDERS)):
        if is_link(path):
            raise ServiceError(f"{path} is a link to another place, igel-mcp does not use it. Remove the link, "
                               "the setup creates a normal folder.")
    if not root.is_dir():
        return
    sid, name = owner(root)
    if not sid:
        raise ServiceError(f"the owner of {root} could not be read, so the folder is not used. "
                           "Run the setup as administrator.")
    if sid not in TRUSTED_OWNERS:
        raise ServiceError(
            f"{root} already exists and belongs to {name or sid}, not to the Administrators. A folder that "
            "another user prepared could give that user access to the passwords of the service. Look at "
            "what is in it, delete the folder, and run the setup again. If it is your own folder from an "
            f"earlier setup, take it over first: takeown /a /r /d y /f \"{root}\"")


def secure_args(root: Path) -> list[list[str]]:
    """Owner Administrators on everything in the folder, and everything below
    it back to the permissions it inherits from the folder. Run before the
    grants of icacls_args."""
    return [["icacls.exe", str(root), "/setowner", ADMINS, "/T", "/C", "/L", "/Q"],
            ["icacls.exe", str(root / "*"), "/reset", "/T", "/C", "/L", "/Q"]]


def secure_data_root(root: Path, run: Any = None, owner: Any = None) -> None:
    """Run secure_args and make sure the folder then belongs to a trusted
    owner. A single file that could not be changed does not stop the setup,
    a folder that is still not ours does."""
    run = run or (lambda args: subprocess.run(args, capture_output=True, text=True))
    for args in secure_args(root):
        run(args)
    sid, name = (owner or _owner)(root)
    if sid not in TRUSTED_OWNERS:
        raise ServiceError(f"{root} could not be handed to the Administrators, it still belongs to "
                           f"{name or sid}. Run the setup as administrator.")


def cleanup_acl_command(root: Path) -> list[str]:
    """PowerShell call that removes every explicit entry on the folder except
    Administrators, SYSTEM and the service account, compared by SID. Prints the
    removed accounts."""
    keep = ", ".join(f"'{s}'" for s in ("S-1-5-32-544", "S-1-5-18", service_sid()))
    script = (f"$p = '{root}'; $keep = @({keep}); $acl = Get-Acl -LiteralPath $p; "
              "foreach ($r in @($acl.Access)) { if (-not $r.IsInherited) { "
              "try { $s = $r.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value } "
              "catch { $s = '' }; if ($keep -notcontains $s) { [void]$acl.RemoveAccessRuleSpecific($r); "
              "$r.IdentityReference.Value } } }; Set-Acl -LiteralPath $p -AclObject $acl")
    return ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script]


def install(start: bool = False) -> str:
    _windows_only()
    exe = _exe()
    root = data_root()
    check_data_root(root)
    for sub in SUBFOLDERS:
        (root / sub).mkdir(parents=True, exist_ok=True)
    _run(sc_create_args(exe))
    _run(["sc.exe", "description", SERVICE_NAME, DESCRIPTION])
    _run(["sc.exe", "failure", SERVICE_NAME, "reset=", "86400",
          "actions=", "restart/60000/restart/60000/restart/60000"])
    _run(["sc.exe", "sidtype", SERVICE_NAME, "unrestricted"])
    secure_data_root(root)
    for args in icacls_args(root):   # the account exists once the service does
        _run(args)
    removed = sorted({r.strip() for folder in (root, root / "logs")
                      for r in _run(cleanup_acl_command(folder)).splitlines() if r.strip()})
    lines = [f"Service {SERVICE_NAME} installed, runs as {ACCOUNT}, delayed automatic start.",
             f"Settings: {env_file()}"]
    if removed:
        lines.append(f"Removed other entries from the folder permissions of {root}: " + ", ".join(removed))
    if not env_file().is_file():
        lines.append("That file does not exist yet: create it (Server mode, "
                     "https://igel-mcp.com/docs/server-mode/) before starting.")
    if start:
        lines.append(start_service())
    return "\n".join(lines)


def start_service() -> str:
    _windows_only()
    _run(["sc.exe", "start", SERVICE_NAME], ok=(0, 1056))   # 1056: already running
    return f"Service {SERVICE_NAME} started, log: {log_file()}"


def stop_service() -> str:
    _windows_only()
    _run(["sc.exe", "stop", SERVICE_NAME], ok=(0, 1062))    # 1062: not running
    return f"Service {SERVICE_NAME} stopping"


def status() -> str:
    _windows_only()
    out = _run(["sc.exe", "query", SERVICE_NAME], ok=(0, 1060))
    # sc.exe prints "STATE : 4  RUNNING", the number is of no use to a reader
    state = next((" ".join(line.split(":", 1)[1].split()[1:]) or line.split(":", 1)[1].strip()
                  for line in out.splitlines() if "STATE" in line), None)
    return f"Service {SERVICE_NAME}: {state or 'not installed'}"


def remove() -> str:
    _windows_only()
    _run(["sc.exe", "stop", SERVICE_NAME], ok=(0, 1060, 1062))
    _run(["sc.exe", "delete", SERVICE_NAME], ok=(0, 1060))
    return f"Service {SERVICE_NAME} removed. Settings and logs stay in {data_root()}"


def run() -> int:
    """Entry point for the service manager (binPath '... service run')."""
    _windows_only()
    import servicemanager
    import win32service
    import win32serviceutil

    from igel_mcp.config import ConfigError
    from igel_mcp.serve import prepare_server

    class Service(win32serviceutil.ServiceFramework):
        _svc_name_ = SERVICE_NAME
        _svc_display_name_ = DISPLAY_NAME

        def __init__(self, args: Any) -> None:
            super().__init__(args)
            self.server: Any = None

        def SvcStop(self) -> None:
            self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
            if self.server is not None:
                self.server.should_exit = True

        def SvcDoRun(self) -> None:
            os.environ.setdefault("IGEL_MCP_ENV_FILE", str(env_file()))
            os.environ.setdefault("IGEL_MCP_SECRET_STORE", "machine")
            try:
                self.server = prepare_server(default_log=str(log_file()))
            except ConfigError as exc:
                servicemanager.LogErrorMsg(f"igel-mcp: {exc}")
                _append_log(f"ERROR igel-mcp service: {exc}")
                return
            except Exception as exc:  # anything else, so the event log says why
                servicemanager.LogErrorMsg(f"igel-mcp: {type(exc).__name__}: {exc}")
                _append_log(f"ERROR igel-mcp service: {type(exc).__name__}: {exc}")
                raise
            servicemanager.LogInfoMsg("igel-mcp started")
            self.server.run()
            servicemanager.LogInfoMsg("igel-mcp stopped")

    servicemanager.Initialize()
    servicemanager.PrepareToHostSingle(Service)
    servicemanager.StartServiceCtrlDispatcher()
    return 0


def _append_log(line: str) -> None:
    try:
        import datetime as dt

        with open(log_file(), "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now().isoformat(sep=' ', timespec='seconds')} {line}\n")
    except OSError:
        pass
