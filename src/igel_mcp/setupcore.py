"""What the setup wizard does, without the window: testable on its own.

Reads and writes the settings file (addresses and names only, secrets go to
the secret store), tests the database and the IMI with the values entered,
fetches and saves the UMS web certificate, creates the read-only SQL Server
login on request, and registers igel-mcp in Claude Desktop.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import json
import os
import secrets as pyrandom
import shutil
import socket
import ssl
import string
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import urlsplit

from igel_mcp import aiclients, credstore

SERVER_NAME = "igel"   # the key under mcpServers in Claude Desktop
_PW_ALPHABET = string.ascii_letters + string.digits + "-_.!#%+"


@dataclass
class Result:
    ok: bool
    message: str


UMS_SERVICE = "IGELRMGUIServer"


def ums_installed_here() -> bool:
    """The UMS server runs on this machine. Its service decides, not the
    program folder: an admin PC with only the UMS Console has
    C:\\Program Files\\IGEL\\RemoteManager too (found in the lab)."""
    if sys.platform == "win32":
        import winreg

        try:
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                           rf"SYSTEM\CurrentControlSet\Services\{UMS_SERVICE}"))
            return True
        except OSError:
            return False
    from igel_mcp.db.derby import UMS_HOMES

    def there(home: str) -> bool:
        try:
            return (Path(home) / "rmguiserver").is_dir()
        except OSError:          # a path of the other platform, or no right to look
            return False

    return any(there(h) for h in UMS_HOMES)


# -- settings file -------------------------------------------------------------

def default_settings_path() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        return base / "igel-mcp" / "igel-mcp.env"
    return Path.home() / ".config" / "igel-mcp" / "igel-mcp.env"


def find_existing_settings() -> Path | None:
    """A settings file from an earlier setup, to start from its values."""
    candidates = [os.environ.get("IGEL_MCP_ENV_FILE", ""), str(default_settings_path()),
                  str(Path.home() / "igel-mcp.env")]
    for c in candidates:
        if c and Path(c).expanduser().is_file():
            return Path(c).expanduser()
    return None


def proposed_settings_path(existing: Path | None) -> Path:
    """Where the settings file goes: an existing file stays where it is, unless
    it lies loose in the user folder, then it moves to the default folder."""
    if existing is None or existing.parent == Path.home():
        return default_settings_path()
    return existing


def move_settings(old: Path, new: Path, values: dict[str, str], remove_old: bool = True) -> list[str]:
    """After the new settings file is written: carry over a certificate that sat
    next to the old file, then remove the old file and certificate, unless an
    AI app still uses them (remove_old False). Returns what was done."""
    done = []
    old, new = old.resolve(), new.resolve()
    if old == new or not old.is_file():
        return done
    ca = values.get("IGEL_MCP_IMI_CA_FILE", "")
    if ca and Path(ca).parent.resolve() == old.parent and Path(ca).is_file() and old.parent != new.parent:
        target = new.parent / Path(ca).name
        target.write_bytes(Path(ca).read_bytes())
        values["IGEL_MCP_IMI_CA_FILE"] = str(target)
        write_settings(new, values)
        if remove_old:
            Path(ca).unlink()
        done.append(f"certificate {'moved' if remove_old else 'copied'} to {target}")
    if remove_old:
        old.unlink()
        done.append(f"old settings file {old} removed")
    return done


def read_settings(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text("utf-8-sig").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and key.strip().startswith("IGEL_MCP_") and not line.strip().startswith("#"):
            values[key.strip()] = value.strip()
    return values


def render_settings(values: dict[str, str]) -> str:
    """The text of the settings file. Secrets are refused, they belong in the store."""
    bad = [k for k in values if k in credstore.SECRET_KEYS]
    if bad:
        raise ValueError(f"secrets do not go into the settings file: {', '.join(bad)}")
    lines = ["# igel-mcp settings, written by igel-mcp configure.",
             "# Addresses and names only, passwords are in the secret store (igel-mcp secret list)."]
    lines += [f"{k}={v}" for k, v in sorted(values.items()) if v != ""]
    return "\n".join(lines) + "\n"


def remove_from_apps(clients: dict[str, Path]) -> list[str]:
    """Take the igel entry out of the given AI apps (id: config file), for
    Claude Desktop out of every place it has. Returns what was done."""
    done = []
    for client_id, config in clients.items():
        client = aiclients.by_id(client_id)
        targets = [config]
        if client_id == "claude":
            targets += [p for p in aiclients.claude_targets() if p != config]
        for target in targets:
            backup = aiclients.unregister(client, target)
            if backup is not None:
                done.append(f"{client.name}: '{SERVER_NAME}' entry removed from {target} (backup {backup.name})")
    return done


def write_settings(path: Path, values: dict[str, str]) -> None:
    """Write the settings file. Secrets are refused, they belong in the store."""
    text = render_settings(values)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, "utf-8")
    os.replace(tmp, path)
    restrict_to_user(path)


def restrict_to_user(path: Path) -> None:
    """The file readable by its user (and SYSTEM) only."""
    if sys.platform == "win32":
        user = os.environ.get("USERNAME", "")
        domain = os.environ.get("USERDOMAIN", "")
        if user:
            account = f"{domain}\\{user}" if domain else user
            subprocess.run(["icacls", str(path), "/inheritance:r", "/grant:r", f"{account}:F",
                            "*S-1-5-18:F"], capture_output=True, check=False)
    else:
        os.chmod(path, 0o600)


@contextlib.contextmanager
def temp_environ(values: dict[str, str], secrets: dict[str, str]) -> Iterator[None]:
    """Run igel-mcp's own config loading against the values in the wizard."""
    saved = {k: v for k, v in os.environ.items() if k.startswith("IGEL_MCP_")}
    try:
        for k in saved:
            del os.environ[k]
        os.environ[credstore.STORE_ENV] = "none"
        for k, v in {**values, **secrets}.items():
            if v:
                os.environ[k] = v
        yield
    finally:
        for k in [k for k in os.environ if k.startswith("IGEL_MCP_")]:
            del os.environ[k]
        os.environ.update(saved)


# -- tests -----------------------------------------------------------------------

def test_database(values: dict[str, str], secrets: dict[str, str]) -> Result:
    from igel_mcp.config import ConfigError, load_db_config
    from igel_mcp.db import DatabaseError, create_backend

    with temp_environ(values, secrets):
        try:
            cfg = load_db_config()
            if cfg is None:
                return Result(False, "no database configured")
            b = create_backend(cfg)
            try:
                rec = b.known("ums_summary").as_records()[0]
            finally:
                with contextlib.suppress(Exception):
                    b.close()
        except (ConfigError, DatabaseError) as exc:
            return Result(False, str(exc))
    return Result(True, f"connected to {b.product_name or b.display_name}, UMS schema "
                        f"{rec['schema_version']}, {rec['devices']} devices")


def test_imi(values: dict[str, str], secrets: dict[str, str]) -> Result:
    from igel_mcp import imi_service as svc
    from igel_mcp.config import ConfigError, load_imi_config
    from igel_mcp.imi import ImiClient, ImiError

    with temp_environ(values, secrets):
        try:
            cfg = load_imi_config()
            if cfg is None:
                return Result(False, "no IMI configured")
            client = ImiClient(cfg)
            try:
                n = len(svc.devices(svc.Reader(client)))
            finally:
                client.close()
        except (ConfigError, ImiError) as exc:
            return Result(False, str(exc))
    return Result(True, f"IMI answers, logged in as {cfg.user}, {n} devices")


# -- UMS web certificate -----------------------------------------------------------

@dataclass
class CertInfo:
    pem: str            # the certificate to trust: the top of the chain the server sent
    subject: str
    issuer: str
    not_after: str
    sha256: str
    trusted_already: bool
    names: tuple[str, ...] = ()   # DNS names and IPs of the server certificate
    name_ok: bool = True           # the host in the address is one of them


_SHORT = {"commonName": "CN", "organizationName": "O", "organizationalUnitName": "OU",
          "countryName": "C", "localityName": "L", "stateOrProvinceName": "ST"}


def _name(rdns: Any) -> str:
    return ", ".join(f"{_SHORT.get(k, k)}={v}" for rdn in rdns for k, v in rdn)


def _decode(der: bytes) -> dict[str, Any]:
    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as f:
        f.write(ssl.DER_cert_to_PEM_cert(der))
    try:
        return ssl._ssl._test_decode_cert(f.name)  # type: ignore[attr-defined]
    finally:
        os.unlink(f.name)


def fetch_certificate(url: str, timeout: float = 10) -> CertInfo:
    """The certificate chain the UMS web server sends. The top certificate is
    what igel-mcp is told to trust: an intermediate or root survives the
    renewal of the server certificate, a self-signed server certificate is
    the top itself."""
    parts = urlsplit(url)
    host, port = parts.hostname or "", parts.port or 443
    trusted, name_ok = True, True
    verifying = ssl.create_default_context()
    verifying.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        with socket.create_connection((host, port), timeout=timeout) as raw:
            with verifying.wrap_socket(raw, server_hostname=host):
                pass
    except ssl.SSLCertVerificationError as exc:
        if "mismatch" in str(exc).lower():     # trusted chain, wrong name in the address
            name_ok = False
            trusted = _trusted_ignoring_name(host, port, timeout)
        else:
            trusted = False
    ctx = ssl.create_default_context()   # reads the certificate to show it, trusts nothing yet
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with socket.create_connection((host, port), timeout=timeout) as raw:
        with ctx.wrap_socket(raw, server_hostname=host) as tls:
            chain: list[bytes] = []
            getter = getattr(tls, "get_unverified_chain", None) or getattr(
                getattr(tls, "_sslobj", None), "get_unverified_chain", None)
            if getter:
                with contextlib.suppress(Exception):
                    chain = [c.public_bytes(ssl._ssl.ENCODING_DER) if hasattr(c, "public_bytes") else c
                             for c in getter()]
            if not chain:
                chain = [tls.getpeercert(binary_form=True)]
    top = chain[-1]
    info = _decode(top)
    leaf = _decode(chain[0])
    names = tuple(v for k, v in leaf.get("subjectAltName", ()) if k in ("DNS", "IP Address")) or tuple(
        v for rdn in leaf.get("subject", ()) for k, v in rdn if k == "commonName")
    if name_ok:
        name_ok = _host_matches(host, names)
    return CertInfo(pem=ssl.DER_cert_to_PEM_cert(top), subject=_name(info.get("subject", ())),
                    issuer=_name(info.get("issuer", ())), not_after=str(info.get("notAfter", "")),
                    sha256=hashlib.sha256(top).hexdigest().upper(), trusted_already=trusted,
                    names=names, name_ok=name_ok)


def _host_matches(host: str, names: tuple[str, ...]) -> bool:
    host = host.lower().rstrip(".")
    for n in (n.lower().rstrip(".") for n in names):
        if n == host or (n.startswith("*.") and host.count(".") == n.count(".") and host.endswith(n[1:])):
            return True
    return not names


def _trusted_ignoring_name(host: str, port: int, timeout: float) -> bool:
    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.check_hostname = False
    try:
        with socket.create_connection((host, port), timeout=timeout) as raw:
            with ctx.wrap_socket(raw, server_hostname=host):
                return True
    except ssl.SSLCertVerificationError:
        return False


def save_certificate(pem: str, settings_path: Path) -> Path:
    path = settings_path.with_name("ums-web-ca.pem")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(pem, "ascii")
    return path


# -- read-only login on SQL Server -------------------------------------------------

def generate_password(length: int = 28) -> str:
    """Meets the Windows password policy, no characters that break connection
    strings or T-SQL literals."""
    while True:
        pw = "".join(pyrandom.choice(_PW_ALPHABET) for _ in range(length))
        if (any(c.islower() for c in pw) and any(c.isupper() for c in pw)
                and any(c.isdigit() for c in pw)):
            return pw


def login_name(host: str | None = None) -> str:
    """The read-only SQL login of this installation: mcp_reader_<computer name>.
    One login per PC, so a new password on one PC locks out no other, and the
    SQL Server log shows which installation connected."""
    import socket

    raw = (host if host is not None else socket.gethostname()).split(".")[0].lower()
    name = "".join(c if c.isalnum() else "_" for c in raw).strip("_")
    return f"mcp_reader_{name}"[:63] if name else "mcp_reader"


def mssql_batches(database: str, schema: str, password: str, login: str = "mcp_reader") -> list[str]:
    from igel_mcp.sqlscripts import render

    if any(c in password for c in "'\";{}="):
        raise ValueError("password with ' \" ; { } = is not allowed here")
    text = render("mssql", database, schema, login=login).replace("<choose a password>", password)
    batches, cur = [], []
    for line in text.splitlines():
        if line.strip().upper() == "GO":
            if any(l.strip() and not l.strip().startswith("--") for l in cur):
                batches.append("\n".join(cur))
            cur = []
        else:
            cur.append(line)
    if any(l.strip() and not l.strip().startswith("--") for l in cur):
        batches.append("\n".join(cur))
    return batches


def _admin_connection(values: dict[str, str], admin_user: str, admin_password: str) -> Any:
    import pyodbc  # type: ignore[import-not-found]

    from igel_mcp.config import DbConfig
    from igel_mcp.db.mssql import connection_string

    cfg = DbConfig(db_type="mssql", host=values.get("IGEL_MCP_DB_HOST", ""),
                   port=int(values.get("IGEL_MCP_DB_PORT") or 1433), name="master",
                   user=admin_user, password=admin_password,
                   schema=values.get("IGEL_MCP_DB_SCHEMA", "") or "rmlogin", sslmode="",
                   max_rows=0, statement_timeout_ms=0, auth="sql" if admin_user else "windows",
                   trust_server_cert=values.get("IGEL_MCP_DB_TRUST_SERVER_CERT", "").lower() == "true")
    conn_str = connection_string(cfg).replace(";ApplicationIntent=ReadOnly", "")
    return pyodbc.connect(conn_str, autocommit=True, timeout=15)


def mssql_login_exists(values: dict[str, str], admin_user: str, admin_password: str,
                       login: str = "mcp_reader") -> Result | bool:
    """Does the read-only login exist already? A new password locks out every
    igel-mcp that uses the same login, which is why each PC gets its own."""
    import pyodbc  # type: ignore[import-not-found]

    try:
        conn = _admin_connection(values, admin_user, admin_password)
    except pyodbc.Error as exc:
        return Result(False, f"cannot connect as administrator: {exc.args[-1] if exc.args else exc}")
    try:
        row = conn.cursor().execute("SELECT COUNT(*) FROM sys.server_principals WHERE name = ?", login).fetchone()
        return bool(row and row[0])
    finally:
        conn.close()


def create_mssql_login(values: dict[str, str], admin_user: str, admin_password: str,
                       reader_password: str, login: str = "mcp_reader") -> Result:
    """Create (or renew) the read-only login with the setup script, as a
    sysadmin. The admin credentials are used for this connection only.
    admin_user empty: Windows authentication as the current user."""
    if not login or not all(c.isalnum() or c == "_" for c in login):
        return Result(False, f"login name {login!r}: letters, digits and _ only")
    import pyodbc  # type: ignore[import-not-found]

    from igel_mcp.config import DbConfig
    from igel_mcp.db.mssql import connection_string

    database = values.get("IGEL_MCP_DB_NAME", "")
    schema = values.get("IGEL_MCP_DB_SCHEMA", "") or "rmlogin"
    cfg = DbConfig(db_type="mssql", host=values.get("IGEL_MCP_DB_HOST", ""),
                   port=int(values.get("IGEL_MCP_DB_PORT") or 1433), name="master",
                   user=admin_user, password=admin_password, schema=schema, sslmode="",
                   max_rows=0, statement_timeout_ms=0, auth="sql" if admin_user else "windows",
                   trust_server_cert=values.get("IGEL_MCP_DB_TRUST_SERVER_CERT", "").lower() == "true")
    conn_str = connection_string(cfg).replace(";ApplicationIntent=ReadOnly", "")
    try:
        conn = pyodbc.connect(conn_str, autocommit=True, timeout=15)
    except pyodbc.Error as exc:
        return Result(False, f"cannot connect as administrator: {exc.args[-1] if exc.args else exc}")
    renewed = False
    try:
        cur = conn.cursor()
        for batch in mssql_batches(database, schema, reader_password, login):
            try:
                cur.execute(batch)
                while cur.nextset():
                    pass
            except pyodbc.Error as exc:
                text = str(exc)
                if "15025" in text:          # login exists: set the new password
                    cur.execute(f"ALTER LOGIN [{login}] WITH PASSWORD = N'{reader_password}'")
                    renewed = True
                elif "15023" in text:        # user exists in the database
                    continue
                else:
                    return Result(False, f"the setup script failed: {exc.args[-1] if exc.args else exc}")
        cur.execute(f"USE [{database}]")
        cur.execute("SELECT COUNT(*) FROM sys.database_permissions WHERE grantee_principal_id = "
                    f"USER_ID('{login}') AND minor_id > 0 AND state_desc = 'DENY'")
        denies = cur.fetchone()[0]
    finally:
        conn.close()
    what = "password renewed for the existing login" if renewed else "login created"
    return Result(True, f"{login}: {what}, {denies} secret columns locked")


# -- Claude Desktop ------------------------------------------------------------------

def claude_config_paths() -> list[Path]:
    return aiclients.claude_config_paths()


def igel_mcp_command() -> str:
    if getattr(sys, "frozen", False):
        from igel_mcp.winservice import program

        return program()
    return shutil.which("igel-mcp") or sys.argv[0]


def register_claude(config_path: Path, command: str, settings_path: Path) -> Path | None:
    return aiclients.register(aiclients.by_id("claude"), config_path, command, settings_path)


# -- finish ------------------------------------------------------------------------

def apply(values: dict[str, str], secrets: dict[str, str], settings_path: Path,
          store: credstore.Store | None, clients: dict[str, Path] | None = None,
          extra: list[str] | None = None) -> list[str]:
    """Write everything, return what was done, one line each. clients maps an
    AI app id (aiclients.CLIENTS) to its config file."""
    done = []
    for client_id, config in (clients or {}).items():      # refused before anything is written
        aiclients.check_target(aiclients.by_id(client_id), config)
    write_settings(settings_path, values)
    done.append(f"settings written to {settings_path}")
    stored = [k for k, v in secrets.items() if v]
    if stored:
        if store is None:
            raise credstore.StoreError("no secret store on this system")
        for k in stored:
            store.set(k, secrets[k])
        done.append(f"{', '.join(stored)} stored in {store.name}")
    for client_id, config in (clients or {}).items():
        client = aiclients.by_id(client_id)
        targets = [config]
        if client_id == "claude":
            targets += [p for p in aiclients.claude_targets() if p != config]
        for target in targets:
            backup = aiclients.register(client, target, igel_mcp_command(), settings_path, extra)
            done.append(f"{client.name}: '{SERVER_NAME}' entry in {target}"
                        + (f" (backup {backup.name})" if backup else ""))
    return done
