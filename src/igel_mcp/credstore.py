"""Passwords and tokens outside the settings file.

The settings file holds addresses and names only. Secrets live in a store:

- user: Windows Credential Manager of the signed-in user (generic credentials
  named igel-mcp/<KEY>, encrypted with that user's DPAPI key). Default on
  Windows, for igel-mcp started by Claude Desktop.
- machine: a file encrypted with DPAPI in machine scope, for the Windows
  service (its virtual account has no Credential Manager an administrator can
  fill). Readable only through the file permissions of its folder, and useless
  on another machine.
- none: no store, secrets come from the environment or the settings file
  (Linux and macOS for now).

IGEL_MCP_SECRET_STORE picks the store. Order of precedence: environment,
settings file, store. Values are never printed and never taken from the
command line.
"""

from __future__ import annotations

import base64
import json
import os
import sys
from pathlib import Path
from typing import Protocol

SECRET_KEYS = (
    "IGEL_MCP_DB_PASSWORD",
    "IGEL_MCP_IMI_PASSWORD",
    "IGEL_MCP_CONNECT_TOKEN",
    "IGEL_MCP_CONNECT_UMS_PASSWORD",
)
STORE_ENV = "IGEL_MCP_SECRET_STORE"
STORES = ("user", "machine", "none")
TARGET_PREFIX = "igel-mcp/"

_ERROR_NOT_FOUND = 1168
_CRYPTPROTECT_UI_FORBIDDEN = 0x1
_CRYPTPROTECT_LOCAL_MACHINE = 0x4


class StoreError(Exception):
    pass


class Store(Protocol):
    name: str

    def get(self, key: str) -> str | None: ...
    def set(self, key: str, value: str) -> None: ...
    def delete(self, key: str) -> bool: ...
    def keys(self) -> list[str]: ...


def check_key(key: str) -> str:
    if key not in SECRET_KEYS:
        raise StoreError(f"{key!r} is not a secret setting, use one of {', '.join(SECRET_KEYS)}")
    return key


class MemoryStore:
    """For tests."""

    name = "memory"

    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self.data.get(key)

    def set(self, key: str, value: str) -> None:
        self.data[check_key(key)] = value

    def delete(self, key: str) -> bool:
        return self.data.pop(key, None) is not None

    def keys(self) -> list[str]:
        return sorted(self.data)


class CredManStore:
    """Windows Credential Manager of the current user."""

    name = "Windows Credential Manager (this user)"

    def __init__(self) -> None:
        try:
            import win32cred  # type: ignore[import-not-found]
        except ImportError as exc:
            raise StoreError("Windows Credential Manager needs pywin32 (install igel-mcp[windows])") from exc
        self._wc = win32cred

    def get(self, key: str) -> str | None:
        try:
            cred = self._wc.CredRead(TARGET_PREFIX + key, self._wc.CRED_TYPE_GENERIC, 0)
        except Exception as exc:  # pywintypes.error
            if getattr(exc, "winerror", None) == _ERROR_NOT_FOUND:
                return None
            raise StoreError(f"cannot read {key} from the Credential Manager: {exc}") from None
        blob = cred.get("CredentialBlob") or b""
        return blob.decode("utf-16-le") if isinstance(blob, bytes) else str(blob)

    def set(self, key: str, value: str) -> None:
        check_key(key)
        try:
            self._wc.CredWrite({
                "Type": self._wc.CRED_TYPE_GENERIC,
                "TargetName": TARGET_PREFIX + key,
                "UserName": key,
                "CredentialBlob": value,
                "Comment": "igel-mcp",
                "Persist": self._wc.CRED_PERSIST_LOCAL_MACHINE,
            }, 0)
        except Exception as exc:
            raise StoreError(f"cannot write {key} to the Credential Manager: {exc}") from None

    def delete(self, key: str) -> bool:
        try:
            self._wc.CredDelete(TARGET_PREFIX + key, self._wc.CRED_TYPE_GENERIC, 0)
            return True
        except Exception as exc:
            if getattr(exc, "winerror", None) == _ERROR_NOT_FOUND:
                return False
            raise StoreError(f"cannot delete {key} from the Credential Manager: {exc}") from None

    def keys(self) -> list[str]:
        try:
            creds = self._wc.CredEnumerate(TARGET_PREFIX + "*", 0) or []
        except Exception as exc:
            if getattr(exc, "winerror", None) == _ERROR_NOT_FOUND:
                return []
            raise StoreError(f"cannot list the Credential Manager: {exc}") from None
        return sorted(c["TargetName"][len(TARGET_PREFIX):] for c in creds)


class DpapiFileStore:
    """A JSON file of DPAPI blobs, machine scope, for the Windows service."""

    name = "encrypted file (machine scope)"

    def __init__(self, path: Path) -> None:
        try:
            import win32crypt  # type: ignore[import-not-found]
        except ImportError as exc:
            raise StoreError("the machine store needs pywin32 (install igel-mcp[windows])") from exc
        self._wc = win32crypt
        self.path = path

    def _load(self) -> dict[str, str]:
        if not self.path.exists():
            return {}
        try:
            return json.loads(self.path.read_text("utf-8"))
        except (OSError, ValueError) as exc:
            raise StoreError(f"cannot read the secret file {self.path}: {exc}") from None

    def _save(self, data: dict[str, str]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1, sort_keys=True), "utf-8")
        os.replace(tmp, self.path)

    def get(self, key: str) -> str | None:
        blob = self._load().get(key)
        if blob is None:
            return None
        try:
            _, raw = self._wc.CryptUnprotectData(base64.b64decode(blob), None, None, None,
                                                 _CRYPTPROTECT_UI_FORBIDDEN)
        except Exception as exc:
            raise StoreError(f"cannot decrypt {key} (made on another machine?): {exc}") from None
        return raw.decode("utf-8")

    def set(self, key: str, value: str) -> None:
        check_key(key)
        blob = self._wc.CryptProtectData(value.encode("utf-8"), "igel-mcp", None, None, None,
                                         _CRYPTPROTECT_UI_FORBIDDEN | _CRYPTPROTECT_LOCAL_MACHINE)
        data = self._load()
        data[key] = base64.b64encode(blob).decode("ascii")
        self._save(data)

    def delete(self, key: str) -> bool:
        data = self._load()
        if key not in data:
            return False
        del data[key]
        self._save(data)
        return True

    def keys(self) -> list[str]:
        return sorted(self._load())


def machine_store_path() -> Path:
    from igel_mcp.winservice import data_root

    return data_root() / "config" / "secrets.dat"


def store_kind() -> str:
    kind = os.environ.get(STORE_ENV, "").strip().lower()
    if not kind:
        return "user" if sys.platform == "win32" else "none"
    if kind not in STORES:
        raise StoreError(f"{STORE_ENV} must be one of {', '.join(STORES)}, got {kind!r}")
    return kind


_override: Store | None = None


def use_store(store: Store | None) -> None:
    """Tests: put a store in place of the configured one."""
    global _override
    _override = store


def open_store(kind: str | None = None) -> Store | None:
    if _override is not None:
        return _override
    kind = kind or store_kind()
    if kind == "user":
        return CredManStore()
    if kind == "machine":
        return DpapiFileStore(machine_store_path())
    return None


def fill_environment() -> None:
    """Put stored secrets into the environment, where the rest of igel-mcp
    reads them. Settings already present (environment, settings file) win."""
    missing = [k for k in SECRET_KEYS if not os.environ.get(k)]
    if not missing:
        return
    store = open_store()
    if store is None:
        return
    for key in missing:
        value = store.get(key)
        if value:
            os.environ[key] = value


def plaintext_secrets(path: str | os.PathLike[str]) -> list[str]:
    """Secret settings with a value in a settings file, for a warning."""
    try:
        text = Path(path).expanduser().read_text("utf-8-sig")
    except OSError:
        return []
    found = []
    for line in text.splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and key.strip() in SECRET_KEYS and value.strip():
            found.append(key.strip())
    return found


def import_env_file(path: str | os.PathLike[str], store: Store) -> list[str]:
    """Move the secrets of a settings file into the store and remove them from
    the file. Comments and other settings stay as they are."""
    p = Path(path).expanduser()
    text = p.read_text("utf-8-sig")
    keep, moved = [], []
    for line in text.splitlines():
        key, sep, value = line.strip().partition("=")
        key = key.strip()
        if sep and key in SECRET_KEYS and value.strip():
            store.set(key, value.strip())
            moved.append(key)
        else:
            keep.append(line)
    if moved:
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text("\n".join(keep) + "\n", "utf-8")
        os.replace(tmp, p)
    return moved
