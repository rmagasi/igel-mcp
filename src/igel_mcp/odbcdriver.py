"""Microsoft ODBC Driver 18 for SQL Server, installed on demand.

igel-mcp needs the driver only for a UMS database on SQL Server, so setup.exe
does not install it. The setup wizard (and 'igel-mcp odbc install') downloads
it from Microsoft when SQL Server is chosen: the pinned file from
odbc-driver.json, checked by SHA256. That pin is the check: the Windows build
verifies that exactly this file carries Microsoft's Authenticode signature, so
a file with the same hash is Microsoft's. It is installed silently with Microsoft's license accepted on the user's behalf and
without closing running programs (MSIRESTARTMANAGERCONTROL=DisableShutdown).
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

DRIVER = "ODBC Driver 18 for SQL Server"
PIN_FILE = Path(__file__).with_name("odbc-driver.json")
LICENSE_PAGE = "https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server"


@dataclass(frozen=True)
class Pin:
    version: str
    url: str
    sha256: str


def pin() -> Pin:
    data = json.loads(PIN_FILE.read_text("utf-8"))
    return Pin(data["version"], data["url"], data["sha256"].upper())


def installed() -> bool:
    if sys.platform == "win32":
        import winreg

        try:
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                           rf"SOFTWARE\ODBC\ODBCINST.INI\{DRIVER}", 0,
                                           winreg.KEY_READ | winreg.KEY_WOW64_64KEY))
            return True
        except OSError:
            return False
    try:
        import pyodbc  # type: ignore[import-not-found]

        return DRIVER in pyodbc.drivers()
    except Exception:
        return False


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(args, capture_output=True, text=True, creationflags=flags)


def download(dest: Path, p: Pin | None = None) -> Path:
    """Download the pinned MSI and check it. Raises on any mismatch."""
    import httpx

    from igel_mcp import tlsutil

    p = p or pin()
    with httpx.stream("GET", p.url, verify=tlsutil.context(), follow_redirects=True, timeout=120) as r:
        r.raise_for_status()
        with dest.open("wb") as f:
            for chunk in r.iter_bytes():
                f.write(chunk)
    digest = hashlib.sha256(dest.read_bytes()).hexdigest().upper()
    if digest != p.sha256:
        dest.unlink(missing_ok=True)
        raise RuntimeError(f"the downloaded driver has SHA256 {digest[:16]}..., expected {p.sha256[:16]}...: "
                           "Microsoft changed the file, a newer igel-mcp knows the new one")
    return dest


def msiexec_args(msi: Path, log: Path) -> list[str]:
    return ["/i", str(msi), "/qn", "/norestart", "IACCEPTMSODBCSQLLICENSETERMS=YES",
            "MSIRESTARTMANAGERCONTROL=DisableShutdown", "/l*v", str(log)]


def is_admin() -> bool:
    if sys.platform != "win32":
        return False
    import ctypes

    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def install(progress: Callable[[str], None] | None = None,
            run: Callable[[list[str]], subprocess.CompletedProcess[str]] = _run) -> tuple[bool, str]:
    """Download, check and install the driver. (ok, message). Without
    administrator rights Windows asks once (UAC)."""
    say = progress or (lambda t: None)
    if sys.platform != "win32":
        return False, "the automatic driver install is for Windows, install it from " + LICENSE_PAGE
    if installed():
        return True, f"{DRIVER} is installed already"
    p = pin()
    work = Path(tempfile.mkdtemp(prefix="igel-mcp-odbc-"))
    msi, log = work / "msodbcsql18.msi", work / "msodbcsql18-install.log"
    try:
        say(f"Downloading {DRIVER} {p.version} from Microsoft")
        download(msi, p)
        say("Installing (Windows may ask for administrator rights)")
        args = msiexec_args(msi, log)
        if is_admin():
            code = run(["msiexec.exe", *args]).returncode
        else:
            quoted = ",".join("'" + a.replace("'", "''") + "'" for a in args)
            ps = (f"try {{ $p = Start-Process msiexec.exe -Verb RunAs -Wait -PassThru -ArgumentList {quoted}; "
                  "exit $p.ExitCode } catch { exit 1602 }")
            code = run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps]).returncode
    except Exception as exc:
        return False, str(exc)
    if code == 1602:
        return False, "the driver install was cancelled (no administrator rights given)"
    if code not in (0, 1641, 3010):
        return False, f"the driver install failed with code {code}, log: {log}"
    if not installed():
        return False, f"the installer finished but the driver is not registered, log: {log}"
    msg = f"{DRIVER} {p.version} installed"
    if code in (1641, 3010):
        msg += ". Windows wants a restart for files that were in use, Test connection shows if the driver works already"
    return True, msg
