"""Server mode set up by the wizard on a Windows UMS server, and the client
side on admin PCs. The wizard page only asks, this module does the work.

Server side (needs administrator rights):
  - the active UMS data source from umsadmin-cli (db list, db show), as values
    for the settings
  - the read-only Derby user for the embedded database, with the rmlogin
    password used once
  - the TLS certificate: a PFX file converted to PEM, or a self-signed one for
    a lab, under %ProgramData%\\igel-mcp\\tls
  - client tokens (the server keeps only hashes) and client files that carry
    address, token and CA certificate to an admin PC
  - the firewall rule for the admin PCs only, the Windows service, and a self
    test with a temporary token

Client side: read a client file, keep the token and the UMS password in the
secret store, test the connection.
"""

from __future__ import annotations

import datetime as dt
import ipaddress
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable

from igel_mcp import credstore
from igel_mcp import tlsutil
from igel_mcp import tokens as tk
from igel_mcp import winservice as ws
from igel_mcp.setupcore import Result, read_settings

UMSADMIN = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "IGEL" / "RemoteManager" / "rmadmin" / "umsadmin-cli.exe"
DB_TYPES = {"sql server": "mssql", "embedded db": "derby", "postgresql": "postgres"}
FIREWALL_RULE = "igel-mcp server mode"
CLIENT_FILE_KIND = "igel-mcp client"
DEFAULT_PORT = 8765
#: the admin PCs of the firewall rule, kept in server.env for the wizard. The service does not read it.
ADMIN_PCS_KEY = "IGEL_MCP_HTTP_ADMIN_PCS"
TEST_CLIENT = "wizard-selftest"
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "igel-mcp-configure", "version": "1"}}}

Runner = Callable[[list[str]], "subprocess.CompletedProcess[str]"]


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(args, capture_output=True, text=True, creationflags=flags)


# -- rights ---------------------------------------------------------------------

def is_admin() -> bool:
    if sys.platform != "win32":
        return os.geteuid() == 0 if hasattr(os, "geteuid") else False
    import ctypes

    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def relaunch_elevated(extra: list[str]) -> bool:
    """Start the wizard again with administrator rights (UAC prompt). True if
    the new process started, the caller then closes this window."""
    import ctypes
    import subprocess as sp

    if getattr(sys, "frozen", False):
        exe, args = sys.executable, extra
    else:
        exe, args = sys.executable, ["-m", "igel_mcp.wizard_web", *extra]
    rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, sp.list2cmdline(args), None, 1)
    return rc > 32


# -- the UMS data source ----------------------------------------------------------

_LIST_ROW = re.compile(r"^(true|false)\s+(\S+)\s+(\S+)\s+(\S+)\s+(.+?)\s+(\d+)\s*$", re.I)


def parse_db_list(text: str) -> list[dict[str, str]]:
    """umsadmin-cli db list: ACTIVE DATABASE HOST USER DB-TYPE ID."""
    rows = []
    for line in text.splitlines():
        m = _LIST_ROW.match(line.strip())
        if m:
            rows.append({"active": m.group(1).lower(), "database": m.group(2), "host": m.group(3),
                         "user": m.group(4), "type": m.group(5).strip(), "id": m.group(6)})
    return rows


def parse_db_show(text: str) -> dict[str, str]:
    """umsadmin-cli db show -i <id>: 'Key: value' lines."""
    out: dict[str, str] = {}
    for line in text.splitlines():
        key, sep, value = line.partition(":")
        if sep and key.strip():
            out[key.strip().lower()] = value.strip()
    return out


def datasource_values(show: dict[str, str]) -> dict[str, str]:
    """Settings for igel-mcp from a data source. igel-mcp runs on the UMS
    server, so the UMS's own view of the database (localhost) is right here."""
    db_type = DB_TYPES.get(show.get("db type", "").lower())
    if not db_type:
        raise ValueError(f"the UMS database type {show.get('db type')!r} is not supported by igel-mcp")
    host = show.get("host", "") or "localhost"
    if show.get("instance"):
        host = f"{host}\\{show['instance']}"
    values = {"IGEL_MCP_DB_TYPE": db_type, "IGEL_MCP_DB_HOST": host,
              "IGEL_MCP_DB_PORT": show.get("port", ""), "IGEL_MCP_DB_NAME": show.get("database/sid", ""),
              "IGEL_MCP_DB_SCHEMA": show.get("schema", "").lower()}
    if db_type == "derby":
        values.update(IGEL_MCP_DB_HOST="localhost", IGEL_MCP_DB_PORT="", IGEL_MCP_DB_NAME="")
    if db_type == "mssql" and "trustservercertificate=true" in show.get("jdbc parameters", "").replace(" ", "").lower():
        values["IGEL_MCP_DB_TRUST_SERVER_CERT"] = "true"
    return values


def active_datasource(run: Runner = _run, exe: Path = UMSADMIN) -> Result | dict[str, str]:
    """The active data source as settings, or a Result saying why not."""
    if not exe.is_file():
        return Result(False, "umsadmin-cli not found, enter the database values by hand")
    r = run([str(exe), "db", "list"])
    if r.returncode != 0:
        return Result(False, "umsadmin-cli db list failed (it needs administrator rights), enter the values by hand")
    active = [row for row in parse_db_list(r.stdout) if row["active"] == "true"]
    if not active:
        return Result(False, "no active data source in the UMS")
    r = run([str(exe), "db", "show", "-i", active[0]["id"]])
    if r.returncode != 0:
        return Result(False, "umsadmin-cli db show failed, enter the values by hand")
    try:
        return datasource_values(parse_db_show(r.stdout))
    except ValueError as exc:
        return Result(False, str(exc))


# -- read-only Derby user ---------------------------------------------------------

def _user_list(raw: Any) -> list[str]:
    return [u.strip() for u in str(raw or "").split(",") if u.strip()]


def derby_access_lists(readonly: Any, full: Any, user: str = "mcp_reader") -> tuple[str, str]:
    """New values for readOnlyAccessUsers and fullAccessUsers: the user added
    to the first, removed from the second, every other user kept."""
    ro = [u for u in _user_list(readonly) if u.lower() != user.lower()] + [user]
    fu = [u for u in _user_list(full) if u.lower() != user.lower()]
    return ",".join(ro), ",".join(fu)


def create_derby_reader(rmlogin_password: str, reader_password: str, user: str = "mcp_reader",
                        connect: Callable[[str, str], Any] | None = None) -> Result:
    """Create or reset the read-only Derby user, connected once as rmlogin.
    The rmlogin password is not kept."""
    if not re.fullmatch(r"[A-Za-z0-9_.!#%+-]{12,}", reader_password):
        return Result(False, "the generated password has characters Derby properties do not take")
    if connect is None:
        connect = _derby_connect
    try:
        conn = connect("rmlogin", rmlogin_password)
    except Exception as exc:
        return Result(False, f"cannot connect as rmlogin: {exc}")
    try:
        def value(name: str) -> Any:
            st = conn.createStatement()
            rs = st.executeQuery(f"VALUES SYSCS_UTIL.SYSCS_GET_DATABASE_PROPERTY('{name}')")
            v = rs.getString(1) if rs.next() else None
            st.close()
            return v

        def setp(name: str, v: str | None) -> None:
            ps = conn.prepareStatement("CALL SYSCS_UTIL.SYSCS_SET_DATABASE_PROPERTY(?, ?)")
            ps.setString(1, name)
            ps.setString(2, v)
            ps.execute()
            ps.close()

        readonly, full = derby_access_lists(value("derby.database.readOnlyAccessUsers"),
                                            value("derby.database.fullAccessUsers"), user)
        setp(f"derby.user.{user}", reader_password)
        setp("derby.database.readOnlyAccessUsers", readonly)
        if value("derby.database.fullAccessUsers") is not None:
            setp("derby.database.fullAccessUsers", full or None)
    except Exception as exc:
        return Result(False, f"creating {user} failed: {exc}")
    finally:
        try:
            conn.close()
        except Exception:
            pass
    return Result(True, f"read-only Derby user {user} created")


def _derby_connect(user: str, password: str) -> Any:
    from igel_mcp.config import load_db_config
    from igel_mcp.db.derby import DerbyBackend
    from igel_mcp.setupcore import temp_environ

    with temp_environ({"IGEL_MCP_DB_TYPE": "derby", "IGEL_MCP_DB_USER": user}, {"IGEL_MCP_DB_PASSWORD": password}):
        cfg = load_db_config()
    backend = DerbyBackend(cfg)
    jpype = backend._jvm()
    props = jpype.JClass("java.util.Properties")()
    props.setProperty("user", user)
    props.setProperty("password", password)
    url = f"jdbc:derby://{cfg.host}:{cfg.port}/{cfg.name}"
    conn = jpype.JClass("java.sql.DriverManager").getConnection(url, props)
    conn.setAutoCommit(True)
    return conn


# -- TLS ----------------------------------------------------------------------------

def _names(cert: Any) -> list[str]:
    from cryptography import x509
    from cryptography.x509.oid import NameOID

    names: list[str] = []
    try:
        names += cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)
    except x509.ExtensionNotFound:
        pass
    for attr in cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME):
        if attr.value not in names:
            names.append(str(attr.value))
    return names


def cert_info(cert_pem: bytes) -> dict[str, Any]:
    from cryptography import x509

    cert = x509.load_pem_x509_certificates(cert_pem)[0]
    return {"names": _names(cert), "subject": cert.subject.rfc4514_string(),
            "issuer": cert.issuer.rfc4514_string(),
            "not_after": cert.not_valid_after_utc.strftime("%Y-%m-%d"),
            "self_signed": cert.issuer == cert.subject}


def load_pfx(data: bytes, password: str) -> tuple[bytes, bytes]:
    """(certificate chain PEM, private key PEM) from a PFX/PKCS#12 file."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.serialization import pkcs12

    try:
        key, cert, extra = pkcs12.load_key_and_certificates(data, password.encode("utf-8") if password else None)
    except ValueError:
        raise ValueError("the PFX file could not be opened: wrong password or not a PFX file") from None
    if key is None or cert is None:
        raise ValueError("the PFX file holds no certificate with a private key")
    chain = cert.public_bytes(serialization.Encoding.PEM) + b"".join(
        c.public_bytes(serialization.Encoding.PEM) for c in (extra or []))
    key_pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption())
    return chain, key_pem


def self_signed(names: list[str], days: int = 825) -> tuple[bytes, bytes]:
    """A self-signed certificate for a lab, with the names as subject
    alternative names. Clients need its public part as CA file."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    names = [n for n in (n.strip() for n in names) if n]
    if not names:
        raise ValueError("give at least one server name")
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, names[0]),
                         x509.NameAttribute(NameOID.ORGANIZATION_NAME, "igel-mcp self-signed")])
    now = dt.datetime.now(dt.timezone.utc)
    sans: list[x509.GeneralName] = []
    for n in names:
        try:
            sans.append(x509.IPAddress(ipaddress.ip_address(n)))
        except ValueError:
            sans.append(x509.DNSName(n))
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(minutes=5)).not_valid_after(now + dt.timedelta(days=days))
            .add_extension(x509.SubjectAlternativeName(sans), critical=False)
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .sign(key, hashes.SHA256()))
    return (cert.public_bytes(serialization.Encoding.PEM),
            key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                              serialization.NoEncryption()))


def tls_paths(root: Path | None = None) -> tuple[Path, Path]:
    root = root or ws.data_root()
    return root / "tls" / "server-cert.pem", root / "tls" / "server-key.pem"


# -- clients ------------------------------------------------------------------------

def client_entries(raw: str) -> list[dict[str, str]]:
    """IGEL_MCP_HTTP_TOKENS as a list for the page: name and mode, no hashes."""
    out = []
    for entry in (e.strip() for e in (raw or "").split(",")):
        if entry:
            parts = entry.split(":")
            try:
                mode, until = tk.entry_options(parts[2:])
            except ValueError:
                mode, until = "full", None
            out.append({"name": parts[0], "mode": mode, "entry": entry,
                        "until": until.isoformat() if until else ""})
    return out


#: passphrase alphabet without look-alikes (no 0 O 1 I L)
_PASS_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
_SCRYPT = {"n": 2 ** 15, "r": 8, "p": 1}


class PassphraseNeeded(ValueError):
    """The client file is encrypted and no passphrase was given."""


def new_passphrase() -> str:
    """Four groups of four, about 79 bits: K7QM-3XHP-9TRW-B2NF."""
    import secrets as _secrets

    chars = [_secrets.choice(_PASS_ALPHABET) for _ in range(16)]
    return "-".join("".join(chars[i:i + 4]) for i in range(0, 16, 4))


def _pass_bytes(passphrase: str) -> bytes:
    """Upper case, without dashes and blanks, so a typed passphrase matches."""
    return "".join(c for c in passphrase.upper() if c.isalnum()).encode("utf-8")


def _file_key(passphrase: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

    return Scrypt(salt=salt, length=32, n=n, r=r, p=p).derive(_pass_bytes(passphrase))


def _bound(name: str, url: str, mode: str) -> bytes:
    """Address, name and mode are bound to the encrypted token: a file with a
    changed address no longer opens, so the token cannot be steered elsewhere."""
    return json.dumps([name, url, mode]).encode("utf-8")


def client_file(url: str, token: str, mode: str, ca_pem: str = "", name: str = "",
                passphrase: str = "") -> str:
    """The file that carries a client's access to an admin PC. With a
    passphrase the token in it is encrypted (scrypt, AES-256-GCM), the
    passphrase goes to the admin on another way than the file."""
    if not passphrase:
        data = {"kind": CLIENT_FILE_KIND, "version": 1, "name": name, "url": url, "token": token,
                "mode": mode, "ca_pem": ca_pem,
                "note": "Holds a secret. Import it with 'Configure igel-mcp' on the admin PC, then delete it."}
        return json.dumps(data, indent=2) + "\n"
    import base64

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    salt, nonce = os.urandom(16), os.urandom(12)
    sealed = AESGCM(_file_key(passphrase, salt, **_SCRYPT)).encrypt(
        nonce, token.encode("utf-8"), _bound(name, url, mode))
    b64 = lambda raw: base64.b64encode(raw).decode("ascii")   # noqa: E731
    data = {"kind": CLIENT_FILE_KIND, "version": 2, "name": name, "url": url, "mode": mode, "ca_pem": ca_pem,
            "kdf": {"name": "scrypt", **_SCRYPT, "salt": b64(salt)}, "cipher": "AES-256-GCM",
            "nonce": b64(nonce), "token_encrypted": b64(sealed),
            "note": "The token is encrypted. Import the file with 'Configure igel-mcp' on the admin PC "
                    "and the passphrase you got separately, then delete it."}
    return json.dumps(data, indent=2) + "\n"


def read_client_file(text: str, passphrase: str = "") -> dict[str, str]:
    """Raises PassphraseNeeded for an encrypted file without a passphrase and
    ValueError for a wrong passphrase, a changed or a foreign file."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        raise ValueError("not an igel-mcp client file") from None
    if not isinstance(data, dict) or data.get("kind") != CLIENT_FILE_KIND:
        raise ValueError("not an igel-mcp client file")
    out = {k: str(data.get(k) or "") for k in ("name", "url", "token", "mode", "ca_pem")}
    if "token_encrypted" in data:
        import base64

        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        if not _pass_bytes(passphrase):
            raise PassphraseNeeded("this client file is protected: enter its passphrase, then open the file again")
        try:
            kdf = data["kdf"]
            n, r, p = int(kdf["n"]), int(kdf["r"]), int(kdf["p"])
            if kdf.get("name") != "scrypt" or not (2 ** 14 <= n <= 2 ** 20 and r == 8 and 1 <= p <= 4):
                raise ValueError
            key = _file_key(passphrase, base64.b64decode(kdf["salt"]), n, r, p)
            out["token"] = AESGCM(key).decrypt(
                base64.b64decode(data["nonce"]), base64.b64decode(data["token_encrypted"]),
                _bound(out["name"], out["url"], out["mode"])).decode("utf-8")
        except InvalidTag:
            raise ValueError("wrong passphrase, or the client file was changed") from None
        except (KeyError, TypeError, ValueError):
            raise ValueError("the client file is damaged") from None
    if not out["url"].startswith("https://") or not out["token"].startswith("igmcp_"):
        raise ValueError("the client file is incomplete (address or token missing)")
    return out


# -- network -----------------------------------------------------------------------

def parse_remote(text: str) -> list[str]:
    """Admin PC addresses for the firewall: IPs or networks, comma or space
    separated. Refuses 'any' and an empty list."""
    items = [i for i in re.split(r"[\s,;]+", text or "") if i]
    if not items:
        raise ValueError("give the addresses of the admin PCs, the rule is never open to everyone")
    out = []
    for i in items:
        try:
            net = ipaddress.ip_network(i, strict=False)
        except ValueError:
            raise ValueError(f"{i!r} is no IP address or network") from None
        if net.prefixlen == 0:
            raise ValueError("a rule for every address is not allowed")
        out.append(str(net.network_address) if net.num_addresses == 1 else str(net))
    return out


def port_in_use(port: int, host: str = "0.0.0.0") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((host, port))
        except OSError:
            return True
    return False


def firewall_commands(port: int, remote: list[str]) -> list[list[str]]:
    return [["netsh", "advfirewall", "firewall", "delete", "rule", f"name={FIREWALL_RULE}"],
            ["netsh", "advfirewall", "firewall", "add", "rule", f"name={FIREWALL_RULE}", "dir=in",
             "action=allow", "protocol=TCP", f"localport={port}", f"remoteip={','.join(remote)}", "profile=any"]]


# -- settings of the service ----------------------------------------------------------

def read_server_settings() -> dict[str, str]:
    path = ws.env_file()
    return read_settings(path) if path.is_file() else {}


def write_server_settings(values: dict[str, str], path: Path | None = None) -> Path:
    """server.env without secrets. Not limited to the current user like the
    per-user settings file: the folder permissions (Administrators, SYSTEM,
    the service) apply."""
    bad = [k for k in values if k in credstore.SECRET_KEYS]
    if bad:
        raise ValueError(f"secrets do not go into the settings file: {', '.join(bad)}")
    path = path or ws.env_file()
    lines = ["# igel-mcp server mode, written by igel-mcp configure.",
             "# Passwords are in the encrypted machine store (igel-mcp secret list --machine)."]
    lines += [f"{k}={v}" for k, v in sorted(values.items()) if v != ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("\n".join(lines) + "\n", "utf-8")
    os.replace(tmp, path)
    return path


def server_values(db: dict[str, str], imi: dict[str, str], port: int, names: list[str],
                  tokens_raw: str, cert: Path | None = None, key: Path | None = None) -> dict[str, str]:
    if cert is None or key is None:
        cert, key = tls_paths()
    values = {k: v for k, v in {**db, **imi}.items() if k not in credstore.SECRET_KEYS}
    values.update({"IGEL_MCP_HTTP_HOST": "0.0.0.0", "IGEL_MCP_HTTP_PORT": str(port),
                   "IGEL_MCP_HTTP_CERT": str(cert), "IGEL_MCP_HTTP_KEY": str(key),
                   "IGEL_MCP_HTTP_NAMES": ",".join(names), "IGEL_MCP_HTTP_TOKENS": tokens_raw,
                   "IGEL_MCP_HTTP_LOG": str(ws.data_root() / "logs" / "server.log")})
    return values


def runs_server_mode(host: str, port: int = DEFAULT_PORT, timeout_s: float = 3) -> bool:
    """True when an igel-mcp server answers on host:port. One request without
    any token or data, the certificate is not checked: the answer is only used
    to tell the admin which path of the wizard fits, nothing is trusted."""
    import httpx

    host = (host or "").strip().split("\\")[0].split(",")[0]
    if not host:
        return False
    try:
        r = httpx.get(f"https://{host}:{port}/mcp", verify=False, timeout=timeout_s)   # noqa: S501
    except (httpx.HTTPError, ValueError):
        return False
    return r.status_code == 401 and "igel-mcp" in r.headers.get("www-authenticate", "")


def probe(url: str, token: str, ca_file: str = "", ums: tuple[str, str] | None = None,
          timeout_s: float = 20) -> Result:
    """One MCP initialize against a server: the same request igel-mcp connect sends."""
    import base64

    import httpx

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json",
               "Accept": "application/json, text/event-stream"}
    if ums:
        headers["IGEL-UMS-Authorization"] = "Basic " + base64.b64encode(f"{ums[0]}:{ums[1]}".encode()).decode()
    try:
        r = httpx.post(url, json=INIT, headers=headers, verify=tlsutil.context(ca_file or None), timeout=timeout_s)
    except httpx.ConnectError as exc:
        text = str(exc)
        clear = tlsutil.explain(text, httpx.URL(url).host)
        if clear:
            return Result(False, clear)
        if "CERTIFICATE_VERIFY_FAILED" in text:
            return Result(False, "the server certificate is not trusted on this machine: import the "
                                 "client file again (it carries the CA) or choose the CA file")
        return Result(False, f"no connection to {url}: {text}")
    except httpx.HTTPError as exc:
        return Result(False, f"no answer from {url}: {exc}")
    if r.status_code == 401:
        return Result(False, "the server refused the token (removed on the server, or a typo)")
    if r.status_code == 421 or "Invalid Host" in r.text:
        return Result(False, "the server does not answer to this name: use a name from its certificate")
    if r.status_code >= 400:
        return Result(False, f"the server answered {r.status_code}: {r.text[:200]}")
    body = r.text
    if "data:" in body and not body.lstrip().startswith("{"):
        body = next((line[5:].strip() for line in body.splitlines() if line.startswith("data:")), "{}")
    try:
        info = json.loads(body).get("result", {}).get("serverInfo", {})
    except (ValueError, AttributeError):
        info = {}
    name = info.get("name", "igel-mcp")
    return Result(True, f"connected to {name} {info.get('version', '')} at {url}".replace("  ", " "))


def apply_server(db: dict[str, str], imi: dict[str, str], secrets: dict[str, str], port: int,
                 names: list[str], tokens_raw: str, cert_pem: bytes | None, key_pem: bytes | None,
                 remote: list[str], run: Runner = _run, wait_s: float = 60,
                 keep: tuple[Path, Path] | None = None,
                 progress: Callable[[int, str], None] | None = None) -> list[str]:
    """Write everything for the service, (re)start it and test it with a
    temporary token. Raises on the first error, returns what was done.
    progress(step, text) reports the steps 1 to len(STEPS)."""
    step = progress or (lambda i, t: None)
    done: list[str] = []
    entries = [e for e in tokens_raw.split(",") if e.strip() and not e.startswith(TEST_CLIENT + ":")]
    if not entries:
        raise ValueError("add at least one client, the service needs a token to start")
    root = ws.data_root()
    ws.check_data_root(root)       # before anything is written there (review M7)
    for sub in ("config", "tls", "logs"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    # Everything that can be checked is checked before the running service is
    # touched, so a wrong input leaves server mode up (review M8).
    cert_path, key_path = keep if (keep and not cert_pem) else tls_paths(root)
    if cert_pem and key_pem:
        try:
            cert_info(cert_pem)
        except Exception as exc:
            raise ValueError(f"the certificate cannot be read: {exc}") from None
    elif not (cert_path.is_file() and key_path.is_file()):
        raise ValueError("no certificate: choose a PFX file or make a self-signed one")
    tk.parse_tokens(",".join(entries))
    env_path = ws.env_file()
    before = {p: (p.read_bytes() if p.is_file() else None)
              for p in (env_path, cert_path, key_path, credstore.machine_store_path())}

    step(1, "Windows service")
    state = ws.status()
    installed = "not installed" not in state

    def put_back() -> str:
        """Previous settings and certificate back, service started again."""
        if not installed or before[env_path] is None:
            return ""
        for path, content in before.items():
            if content is not None:
                path.write_bytes(content)
        run(["sc.exe", "stop", ws.SERVICE_NAME])
        _wait_state("STOPPED", run, wait_s)
        run(["sc.exe", "start", ws.SERVICE_NAME])
        return " The previous configuration was put back and the service started again."

    try:
        if installed:
            run(["sc.exe", "stop", ws.SERVICE_NAME])
            _wait_state("STOPPED", run, wait_s)
            r = run(ws.sc_config_args(ws.program()))      # an older setup may point elsewhere
            if r.returncode != 0:
                raise RuntimeError(f"updating the service failed: {(r.stdout + r.stderr).strip()[-200:]}")
            # an older setup did not set the owner: do it on every re-apply, then the grants again
            ws.secure_data_root(root, run)
            for args in ws.icacls_args(root):
                run(args)
        else:
            done.append(ws.install(start=False).splitlines()[0])
        step(2, "Certificate and settings")
        if cert_pem and key_pem:
            cert_path.write_bytes(cert_pem)
            key_path.write_bytes(key_pem)
            done.append(f"certificate and key written to {cert_path.parent}")
        store = credstore.DpapiFileStore(credstore.machine_store_path())
        stored = [k for k, v in secrets.items() if v]
        for k in stored:
            store.set(k, secrets[k])
        if stored:
            done.append(f"{', '.join(stored)} stored in the encrypted machine store")
        test_token, test_entry = tk.new_token(TEST_CLIENT)
        values = server_values(db, imi, port, names, ",".join(entries + [test_entry]), cert_path, key_path)
        # also in the settings: an uninstall removes the firewall rule, and the wizard
        # of the next setup could otherwise not offer the addresses again
        values[ADMIN_PCS_KEY] = ",".join(remote)
        write_server_settings(values)
        step(3, "Firewall rule")
        for cmd in firewall_commands(port, remote):
            r = run(cmd)
            if cmd[4] == "add" and r.returncode != 0:
                raise RuntimeError(f"firewall rule failed: {(r.stdout + r.stderr).strip()[-200:]}")
        done.append(f"firewall rule '{FIREWALL_RULE}': TCP {port} from {', '.join(remote)}")
    except Exception as exc:
        raise RuntimeError(f"{exc}.{put_back()}") from None
    try:
        step(4, "Starting the service")
        run(["sc.exe", "start", ws.SERVICE_NAME])
        _wait_state("RUNNING", run, wait_s)
        step(5, "Self test")
        url = f"https://{names[0]}:{port}/mcp"
        ca = str(cert_path) if cert_info(cert_path.read_bytes())["self_signed"] else ""
        result = Result(False, "the service did not answer")
        deadline = time.monotonic() + wait_s
        while time.monotonic() < deadline:
            result = probe(url, test_token, ca, timeout_s=10)
            if result.ok or "refused the token" in result.message or "not trusted" in result.message:
                break
            time.sleep(2)
    except Exception as exc:
        result = Result(False, str(exc))
    step(6, "Removing the test token")
    if not result.ok:
        restored = put_back()
        if not restored:       # first setup: nothing to go back to, keep the new settings without the test token
            values["IGEL_MCP_HTTP_TOKENS"] = ",".join(entries)
            write_server_settings(values)
        raise RuntimeError(f"self test failed: {result.message}. Log: {values['IGEL_MCP_HTTP_LOG']}.{restored}")
    values["IGEL_MCP_HTTP_TOKENS"] = ",".join(entries)
    write_server_settings(values)
    run(["sc.exe", "stop", ws.SERVICE_NAME])
    _wait_state("STOPPED", run, wait_s)
    run(["sc.exe", "start", ws.SERVICE_NAME])
    done.append(f"service {ws.SERVICE_NAME} {'restarted' if installed else 'installed and started'}, "
                f"self test: {result.message}")
    return done


STEPS = ["Windows service", "Certificate and settings", "Firewall rule", "Starting the service",
         "Self test", "Removing the test token"]


def _wait_state(state: str, run: Runner, wait_s: float) -> None:
    deadline = time.monotonic() + wait_s
    while time.monotonic() < deadline:
        out = run(["sc.exe", "query", ws.SERVICE_NAME]).stdout
        if state in out or (state == "STOPPED" and "1060" in out):
            return
        time.sleep(1)
    raise RuntimeError(f"service {ws.SERVICE_NAME} did not reach {state} within {int(wait_s)} s. "
                       f"See {ws.data_root() / 'logs'} and the Windows System event log (Service Control Manager)")
