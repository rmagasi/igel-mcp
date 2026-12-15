"""Taking igel-mcp off a machine: igel-mcp cleanup, and the uninstaller.

Four parts, each on its own:
- apps: the igel entry in the AI apps of the current user (a backup of each
  config file is kept). After an uninstall that entry points to a missing exe.
- user data: the current user's stored token and passwords, settings file,
  server certificate copy and setup log.
- server: the Windows service and the firewall rule of server mode.
- server data: %ProgramData%\\igel-mcp with settings, machine secrets,
  certificate and logs.

The uninstaller does apps (for the user who runs it) and server by itself,
because both are broken without the program. Data is only removed on request.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Callable

from igel_mcp import aiclients as ai
from igel_mcp import credstore
from igel_mcp import setupcore as sc
from igel_mcp import winservice as ws

FIREWALL_RULE = "igel-mcp server mode"


def apps() -> list[str]:
    done = []
    for client in ai.CLIENTS:
        for path in client.paths():
            try:
                backup = ai.unregister(client, path)
            except (OSError, ValueError) as exc:
                done.append(f"{client.name}: {path} left as it is ({exc})")
                continue
            if backup is not None:
                done.append(f"{client.name}: igel entry removed from {path} (backup {backup.name})")
    return done


def user_data(store: Any = None, open_store: Callable[[], Any] | None = None) -> list[str]:
    done = []
    if store is None:
        try:
            store = (open_store or (lambda: credstore.open_store("user")))()
        except credstore.StoreError:
            store = None
    if store is not None:
        gone = []
        for key in credstore.SECRET_KEYS:
            try:
                if store.delete(key):
                    gone.append(key)
            except credstore.StoreError:
                pass
        if gone:
            done.append(f"removed from the secret store: {', '.join(gone)}")
    folders = [sc.default_settings_path().parent]
    local = os.environ.get("LOCALAPPDATA")
    if local:
        folders.append(Path(local) / "igel-mcp")
    for folder in folders:
        if folder.name == "igel-mcp" and folder.is_dir():
            shutil.rmtree(folder, ignore_errors=True)
            done.append(f"{folder} removed" if not folder.exists() else f"{folder} could not be removed completely")
    return done


def server(run: Callable[[list[str]], Any] | None = None) -> list[str]:
    import subprocess

    def default(cmd: list[str]) -> Any:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    run = run or default
    done = []
    query = run(["sc.exe", "query", ws.SERVICE_NAME])
    if query.returncode == 0:
        run(["sc.exe", "stop", ws.SERVICE_NAME])
        r = run(["sc.exe", "delete", ws.SERVICE_NAME])
        done.append(f"service {ws.SERVICE_NAME} removed" if r.returncode == 0
                    else f"service {ws.SERVICE_NAME} could not be removed: {(r.stdout + r.stderr).strip()[-160:]}")
    shown = run(["netsh", "advfirewall", "firewall", "show", "rule", f"name={FIREWALL_RULE}"])
    if shown.returncode == 0:
        r = run(["netsh", "advfirewall", "firewall", "delete", "rule", f"name={FIREWALL_RULE}"])
        done.append(f"firewall rule '{FIREWALL_RULE}' removed" if r.returncode == 0
                    else f"firewall rule '{FIREWALL_RULE}' could not be removed, run as administrator")
    return done


def server_data() -> list[str]:
    root = ws.data_root()
    if root.name != ws.SERVICE_NAME or not root.is_dir():
        return []
    shutil.rmtree(root, ignore_errors=True)
    return [f"{root} removed" if not root.exists() else f"{root} could not be removed completely, run as administrator"]


def run(*, with_apps: bool = True, data: bool = False, with_server: bool = False) -> list[str]:
    done: list[str] = []
    if with_apps:
        done += apps()
    if data:
        done += user_data()
    if with_server:
        done += server()
        if data:
            done += server_data()
    return done
