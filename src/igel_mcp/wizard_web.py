"""Configure igel-mcp: the setup wizard. A page (ui/index.html, Microsoft's
Fluent UI Web Components, Windows 11 look) in an Edge WebView2 window through
pywebview. The page calls the Api below, the work is in setupcore.

Generated passwords and the accepted certificate stay in this process, the
page never sees them.
"""

from __future__ import annotations

import os
import json
import socket
import time
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from igel_mcp import __version__, _build, credstore
from igel_mcp import aiclients as ai
from igel_mcp import odbcdriver
from igel_mcp import serversetup as ss
from igel_mcp import setupcore as sc
from igel_mcp import tokens as tk
from igel_mcp import winservice as ws

UI_DIR = Path(__file__).resolve().parent / "ui"


def _dark() -> bool:
    try:
        import darkdetect  # type: ignore[import-not-found]

        return (darkdetect.theme() or "Light").lower() == "dark"
    except Exception:
        return False


def _r(result: sc.Result) -> dict[str, Any]:
    return {"ok": result.ok, "message": result.message}


# file dialog filters: pywebview accepts only 'Words (*.ext;*.ext2)', letters, digits
# and spaces in the description, no hyphen in an extension (else the dialog never opens)
FILE_TYPES = {"pfx": ("Certificate with key (*.pfx;*.p12)", "All files (*.*)"),
              "client": ("Client file (*.igelmcp)", "All files (*.*)"),
              "json": ("JSON (*.json)", "All files (*.*)"), "toml": ("TOML (*.toml)", "All files (*.*)"), "env": ("Settings (*.env)", "All files (*.*)"),
              "sql": ("SQL (*.sql)",)}


def setup_log(server: bool) -> Path:
    """Where the wizard writes what it did: messages only, never a password
    or token. Server mode next to the service log, else per user."""
    if server:
        return ws.data_root() / "logs" / "setup.log"
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "state")
    return Path(base) / "igel-mcp" / "setup.log"


def _log(path: Path, title: str, lines: list[str]) -> str:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with path.open("a", encoding="utf-8") as f:
            f.write(f"{stamp} {title}\n" + "".join(f"    {line}\n" for line in lines))
        return str(path)
    except OSError:
        return ""


DB_KEYS = ("IGEL_MCP_DB_TYPE", "IGEL_MCP_DB_HOST", "IGEL_MCP_DB_PORT", "IGEL_MCP_DB_NAME", "IGEL_MCP_DB_SCHEMA",
           "IGEL_MCP_DB_USER", "IGEL_MCP_DB_AUTH", "IGEL_MCP_DB_TRUST_SERVER_CERT")
IMI_KEYS = ("IGEL_MCP_IMI_URL", "IGEL_MCP_IMI_USER", "IGEL_MCP_IMI_CA_FILE")
ENABLE_KEY = "IGEL_MCP_ENABLE_TOOLS"
LOGIN_HISTORY = ("ums_login_history", "imi_login_history")


def _tool_names(raw: str) -> list[str]:
    return [n.strip() for n in (raw or "").replace(";", ",").split(",") if n.strip()]


def enable_tools(current: str, login_history: bool) -> str:
    """IGEL_MCP_ENABLE_TOOLS with the login history tools added or taken out,
    every other name kept."""
    names = [n for n in _tool_names(current) if n not in LOGIN_HISTORY]
    if login_history:
        names += list(LOGIN_HISTORY)
    return ",".join(names)


class Api:
    def __init__(self, store: credstore.Store | None = None, role: str = "local", accepted: bool = False,
                 open_file: str = "") -> None:
        # a client file the wizard was started with (double-click on a .igelmcp file)
        self._open_file = Path(open_file) if open_file and Path(open_file).is_file() else None
        self._role = role
        self._accepted = accepted
        self._admin = ss.is_admin() if role == "server" else False
        if store is None and role == "server" and self._admin:
            store = credstore.DpapiFileStore(credstore.machine_store_path())   # the service's store
        if store is None:
            try:
                store = credstore.open_store()
            except credstore.StoreError:
                store = None
        self._store = store
        self._window: Any = None
        self._source_path = sc.find_existing_settings()   # read values from here
        self._settings_path = sc.proposed_settings_path(self._source_path)
        self._values = sc.read_settings(self._source_path) if self._source_path else {}
        self._pending: dict[str, str] = {}     # generated passwords, kept here
        self._cert_pem: str | None = None
        self._offered_cert: str | None = None
        self._tls: tuple[bytes, bytes] | None = None      # server certificate chain and key, written at Finish
        self._clients: list[dict[str, Any]] = []
        self._client_tokens: dict[str, tuple[str, str]] = {}   # name: (token, url), this session only
        self._remote_ca = ""
        self._client_file: Path | None = None
        if role == "server" and self._admin:
            server = ss.read_server_settings()
            self._values = {k: v for k, v in server.items() if k in DB_KEYS + IMI_KEYS} or self._values
            self._clients = [{"name": c["name"], "mode": c["mode"], "entry": c["entry"], "isNew": False}
                             for c in ss.client_entries(server.get("IGEL_MCP_HTTP_TOKENS", ""))]
            self._server = server
        else:
            self._server = {}

    # -- helpers ---------------------------------------------------------------

    def _stored(self, key: str) -> str:
        if self._store is None:
            return ""
        try:
            return self._store.get(key) or ""
        except credstore.StoreError:
            return ""

    def _secrets(self, secrets: dict[str, str]) -> dict[str, str]:
        """Typed value, else a generated one, else the stored one."""
        return {k: (v or self._pending.get(k) or self._stored(k)) for k, v in secrets.items()}

    def _with_cert(self, values: dict[str, str], settings_path: str = "") -> dict[str, str]:
        values = dict(values)
        if self._cert_pem:
            if settings_path:
                values["IGEL_MCP_IMI_CA_FILE"] = str(Path(settings_path).with_name("ums-web-ca.pem"))
            else:
                tmp = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False)
                tmp.write(self._cert_pem)
                tmp.close()
                values["IGEL_MCP_IMI_CA_FILE"] = tmp.name
        elif "IGEL_MCP_IMI_URL" in values and self._values.get("IGEL_MCP_IMI_CA_FILE"):
            values["IGEL_MCP_IMI_CA_FILE"] = self._values["IGEL_MCP_IMI_CA_FILE"]
        return values

    def _moves(self, settings_path: str) -> bool:
        """The settings go to another file than the one they were read from."""
        if not self._source_path or not settings_path:
            return False
        return Path(settings_path).expanduser().resolve() != self._source_path.resolve()

    def _still_used(self, clients: dict[str, str]) -> list[str]:
        """AI apps that keep pointing at the old settings file after Finish:
        those not updated this time."""
        if not self._source_path:
            return []
        updated = {ai.by_id(c).name for c in clients}
        return [n for n in ai.references(self._source_path) if n not in updated]

    def _configured_as(self) -> str:
        """One sentence on what is set up, for the first page. Empty when nothing is."""
        v = self._values
        if self._role == "server" or (sc.ums_installed_here() and _service_state() not in ("", "not installed")):
            return "Server mode: the igel-mcp service on this UMS server answers the admin PCs."
        if v.get("IGEL_MCP_CONNECT_URL"):
            return f"This PC is a client of the igel-mcp server {v['IGEL_MCP_CONNECT_URL']}."
        parts = []
        if v.get("IGEL_MCP_DB_TYPE") or v.get("IGEL_MCP_DB_HOST"):
            where = v.get("IGEL_MCP_DB_HOST") or "this server"
            parts.append(f"the UMS database on {where}")
        if v.get("IGEL_MCP_IMI_URL"):
            parts.append(f"the IMI at {v['IGEL_MCP_IMI_URL']}")
        return f"This PC reads {' and '.join(parts)} directly." if parts else ""

    @staticmethod
    def _chosen(clients: dict[str, str] | None) -> dict[str, str]:
        return {k: v for k, v in (clients or {}).items() if v}

    # -- called by the page ----------------------------------------------------

    def state(self) -> dict[str, Any]:
        v = self._values
        src = v.get("IGEL_MCP_DB_TYPE") or ("none" if v.get("IGEL_MCP_IMI_URL") and not v.get("IGEL_MCP_DB_HOST") else "mssql")
        apps = []
        for c in ai.CLIENTS:
            paths = c.paths()
            apps.append({"id": c.id, "name": c.name, "note": c.note, "kind": c.kind,
                         "path": str(paths[0]) if paths else "", "detected": c.detect()})
        return {"values": v, "source": src, "dark": _dark(),
                "version": __version__ + (f" (build {_build.BUILD})" if _build.BUILD else ""),
                "settings_path": str(self._settings_path),
                "settings_from": str(self._source_path) if self._moves(str(self._settings_path)) else "",
                "apps": apps,
                "store_name": self._store.name if self._store else "",
                "ums_here": sc.ums_installed_here(),
                "stored": {k: bool(self._stored(k)) for k in credstore.SECRET_KEYS},
                "pendingDbPassword": False, "pendingToken": False,
                "role": self._role, "admin": self._admin, "server": self._server_state(),
                "server_steps": ss.STEPS, "fqdn": socket.getfqdn(), "accepted": self._accepted,
                "open_file": self._open_file.name if self._open_file else "",
                "configured_as": self._configured_as(),
                "login_history": bool(set(LOGIN_HISTORY) & set(_tool_names(
                    (self._server or {}).get(ENABLE_KEY) or v.get(ENABLE_KEY, "")))),
                "enable_other": enable_tools((self._server or {}).get(ENABLE_KEY) or v.get(ENABLE_KEY, ""), False),
                "registered_apps": ai.registered(),
                "configured": bool(v.get("IGEL_MCP_DB_HOST") or v.get("IGEL_MCP_DB_TYPE")
                                   or v.get("IGEL_MCP_IMI_URL") or v.get("IGEL_MCP_CONNECT_URL")),
                "service_exists": _service_state() not in ("", "not installed"), "store_kind": self._store_kind(),
                "odbc": odbcdriver.installed(), "odbc_version": odbcdriver.pin().version,
                "db_login": self.db_login(v)}

    def install_odbc(self) -> dict[str, Any]:
        """Download, check and install ODBC Driver 18, progress on the database page."""
        def say(text: str) -> None:
            if self._window is not None:
                try:
                    self._window.evaluate_js(f"window.odbcProgress({json.dumps(text)})")
                except Exception:
                    pass
        ok, msg = odbcdriver.install(progress=say)
        _log(setup_log(self._role == "server" and self._admin), "ODBC driver: " + ("installed" if ok else "not installed"), [msg])
        return {"ok": ok, "message": msg, "installed": odbcdriver.installed()}

    def open_url(self, url: str) -> None:
        import webbrowser

        if url.startswith("https://"):
            webbrowser.open(url)

    def _store_kind(self) -> str:
        if self._role == "server" and self._admin:
            return "the encrypted machine store of the service"
        return self._store.name if self._store else ""

    def fit(self, width: int, height: int) -> None:
        """Grow the window to its content, the page measures what it needs."""
        if self._window is not None:
            try:
                self._window.resize(int(width), int(height))
            except Exception:
                pass

    # -- server mode -------------------------------------------------------------

    def _cert_paths(self) -> tuple[Path, Path]:
        """The certificate in use: from server.env when set, else the default place."""
        c, k = self._server.get("IGEL_MCP_HTTP_CERT"), self._server.get("IGEL_MCP_HTTP_KEY")
        return (Path(c), Path(k)) if c and k else ss.tls_paths()

    def _server_state(self) -> dict[str, Any] | None:
        if not (self._role == "server" and self._admin):
            return None
        cert, _ = self._cert_paths()
        cert_text = ""
        if cert.is_file():
            try:
                info = ss.cert_info(cert.read_bytes())
                cert_text = f"{', '.join(info['names'])}, valid until {info['not_after']}" + (
                    ", self-signed" if info["self_signed"] else "")
            except Exception:
                cert_text = ""
        names = [n for n in self._server.get("IGEL_MCP_HTTP_NAMES", "").split(",") if n]
        return {"clients": self._client_list(), "port": self._server.get("IGEL_MCP_HTTP_PORT", ""),
                "name": names[0] if names else "", "cert": cert_text,
                "remote": self._admin_pcs()}

    def _admin_pcs(self) -> str:
        """The admin PCs for the Network page: from the firewall rule, and when an uninstall
        removed the rule, from the settings of the last setup."""
        return _firewall_remote() or ", ".join(
            a.strip() for a in self._server.get(ss.ADMIN_PCS_KEY, "").split(",") if a.strip())

    def _client_list(self) -> list[dict[str, Any]]:
        today = time.strftime("%Y-%m-%d")
        return [{"name": c["name"], "mode": c["mode"], "isNew": c["isNew"], "until": c.get("until", ""),
                 "expired": bool(c.get("until")) and c["until"] < today} for c in self._clients]

    def _server_ca_pem(self) -> str:
        """The CA a client needs: the server certificate itself when it is self-signed."""
        current = self._cert_paths()[0]
        cert = self._tls[0] if self._tls else (current.read_bytes() if current.is_file() else b"")
        if cert and ss.cert_info(cert)["self_signed"]:
            return cert.decode("ascii")
        return ""

    def datasource(self) -> dict[str, Any]:
        r = ss.active_datasource()
        if isinstance(r, sc.Result):
            return _r(r)
        return {"ok": True, "values": r}

    def relaunch_admin(self) -> dict[str, Any]:
        try:
            ok = ss.relaunch_elevated(["--server", "--accepted"])
        except Exception as exc:
            return {"ok": False, "message": _problem(exc)}
        if ok:
            self.close()
            return {"ok": True, "message": ""}
        return {"ok": False, "message": "Windows did not start the wizard as administrator (cancelled?)"}

    def create_derby_user(self, rmlogin_password: str) -> dict[str, Any]:
        pw = sc.generate_password()
        r = ss.create_derby_reader(rmlogin_password, pw)
        if r.ok:
            self._pending["IGEL_MCP_DB_PASSWORD"] = pw
            return {"ok": True, "message": r.message + ", its password is stored at Finish"}
        return _r(r)

    def _tls_result(self, chain: bytes, key: bytes, message: str) -> dict[str, Any]:
        info = ss.cert_info(chain)
        self._tls = (chain, key)
        summary = f"{', '.join(info['names'])}, valid until {info['not_after']}" + (
            ", self-signed" if info["self_signed"] else f", issued by {info['issuer']}")
        return {"ok": True, "message": message, "names": info["names"], "summary": summary}

    def tls_pfx(self, path: str, password: str) -> dict[str, Any]:
        try:
            chain, key = ss.load_pfx(Path(path).expanduser().read_bytes(), password)
            return self._tls_result(chain, key, "Certificate loaded, written at Finish")
        except (OSError, ValueError) as exc:
            return {"ok": False, "message": str(exc)}

    def tls_self_signed(self, names_text: str) -> dict[str, Any]:
        names = [n for n in names_text.replace(";", ",").replace(" ", ",").split(",") if n]
        try:
            chain, key = ss.self_signed(names)
        except ValueError as exc:
            return {"ok": False, "message": str(exc)}
        return self._tls_result(chain, key, "Self-signed certificate made, written at Finish. "
                                            "Client files carry its public part")

    def client_add(self, name: str, imi: bool, http_name: str, port: str, days: str = "") -> dict[str, Any]:
        import datetime as dt

        name = (name or "").strip()
        until = None
        if str(days or "").strip():
            try:
                n = int(str(days).strip())
            except ValueError:
                n = -1
            if not 1 <= n <= 3650:
                return {"ok": False, "message": "Ends after: a number of days from 1 to 3650, or empty for no end date"}
            until = dt.date.today() + dt.timedelta(days=n)
        if any(c["name"].lower() == name.lower() for c in self._clients):
            return {"ok": False, "message": f"a client named {name!r} exists already, remove it first"}
        if not http_name:
            return {"ok": False, "message": "set the address for clients on the certificate page first"}
        try:
            token, entry = tk.new_token(name, "imi" if imi else "full", until)
        except ValueError as exc:
            return {"ok": False, "message": str(exc)}
        self._clients.append({"name": name, "mode": "imi" if imi else "full", "entry": entry, "isNew": True,
                              "until": until.isoformat() if until else ""})
        self._client_tokens[name] = (token, f"https://{http_name}:{port or ss.DEFAULT_PORT}/mcp")
        return {"ok": True, "message": f"Client {name} added, active after Finish", "clients": self._client_list()}

    def client_token(self, name: str) -> dict[str, Any]:
        token = self._client_tokens.get(name)
        return {"ok": bool(token), "text": token[0] if token else "the token is only shown when the client is added"}

    def client_save(self, name: str) -> dict[str, Any]:
        token = self._client_tokens.get(name)
        if not token:
            return {"ok": False, "message": "only a client added in this session has its token"}
        mode = next(c["mode"] for c in self._clients if c["name"] == name)
        path = self.browse("client", str(Path.home() / "Desktop" / f"{name}.igelmcp"), save=True)
        if not path:
            return {"ok": False, "message": ""}
        passphrase = ss.new_passphrase()
        self._last_passphrase = passphrase
        Path(path).write_text(
            ss.client_file(token[1], token[0], mode, self._server_ca_pem(), name, passphrase), "utf-8")
        return {"ok": True, "passphrase": passphrase,
                "message": f"Client file saved: {path}. The token in it is encrypted, the admin needs "
                           "the passphrase to import it"}

    def copy_passphrase(self) -> dict[str, Any]:
        """The passphrase of the client file saved last, to the Windows clipboard."""
        text = getattr(self, "_last_passphrase", "")
        if not text:
            return {"ok": False, "message": "save the client file first"}
        try:
            _to_clipboard(text)
        except (OSError, subprocess.SubprocessError) as exc:
            return {"ok": False, "message": f"copying failed, mark the passphrase and press Ctrl+C: {exc}"}
        return {"ok": True, "message": "Passphrase copied. Paste it into a chat or message to the admin, "
                                       "not into the mail with the file"}

    def client_remove(self, name: str) -> dict[str, Any]:
        self._clients = [c for c in self._clients if c["name"] != name]
        self._client_tokens.pop(name, None)
        return {"ok": True, "clients": self._client_list()}

    def check_network(self, port: str, remote: str) -> dict[str, Any]:
        try:
            p = int(port)
            if not 1024 <= p <= 65535:
                raise ValueError
        except ValueError:
            return {"ok": False, "message": "the port must be a number from 1024 to 65535"}
        try:
            ss.parse_remote(remote)
        except ValueError as exc:
            return {"ok": False, "message": str(exc)}
        ours = "RUNNING" in _service_state() and str(p) == self._server.get("IGEL_MCP_HTTP_PORT", "")
        if not ours and ss.port_in_use(p):
            return {"ok": False, "message": f"port {p} is in use by another program, choose another one"}
        return {"ok": True, "message": ""}

    def _server_parts(self, values: dict[str, str], secrets: dict[str, str], port: str, name: str,
                      remote: str) -> tuple[dict[str, str], dict[str, str], dict[str, str], list[str], list[str]]:
        db = {k: v for k, v in values.items() if k in DB_KEYS}
        imi = {k: v for k, v in values.items() if k in IMI_KEYS}
        if values.get(ENABLE_KEY):
            imi[ENABLE_KEY] = values[ENABLE_KEY]      # goes into server.env with the other settings
        if self._cert_pem:
            imi["IGEL_MCP_IMI_CA_FILE"] = str(ws.data_root() / "config" / "ums-web-ca.pem")
        elif imi.get("IGEL_MCP_IMI_URL") and self._values.get("IGEL_MCP_IMI_CA_FILE"):
            imi["IGEL_MCP_IMI_CA_FILE"] = self._values["IGEL_MCP_IMI_CA_FILE"]
        current = self._cert_paths()[0]
        cert = self._tls[0] if self._tls else (current.read_bytes() if current.is_file() else b"")
        names = [name] + [n for n in (ss.cert_info(cert)["names"] if cert else []) if n != name]
        return db, imi, self._secrets(secrets), names, ss.parse_remote(remote)

    def server_summary(self, values: dict[str, str], secrets: dict[str, str], port: str, name: str,
                       remote: str) -> dict[str, Any]:
        try:
            db, imi, sec, names, addrs = self._server_parts(values, secrets, port, name, remote)
        except ValueError as exc:
            return {"lines": [str(exc)]}
        lines = [f"Settings: {ws.env_file()}"] + [f"  {k}={v}" for k, v in sorted({**db, **imi}.items()) if v]
        stored = [k for k, v in sec.items() if v]
        if stored:
            lines.append(f"Encrypted machine store: {', '.join(stored)}")
        lines.append(f"HTTPS on port {port}, clients use https://{name}:{port}/mcp")
        lines.append("Certificate: " + ("new, written to " + str(ss.tls_paths()[0].parent) if self._tls else "the current one"))
        lines.append("Clients: " + ", ".join(f"{c['name']} ({'own UMS account' if c['mode'] == 'imi' else 'full'})"
                                            for c in self._clients))
        lines.append(f"Firewall rule '{ss.FIREWALL_RULE}': TCP {port} from {', '.join(addrs)}")
        lines.append(f"Windows service {ws.SERVICE_NAME}: {_service_state() or 'not installed'}, "
                     "installed or restarted, then a self test")
        return {"lines": lines}

    def server_finish(self, values: dict[str, str], secrets: dict[str, str], port: str, name: str,
                      remote: str) -> dict[str, Any]:
        try:
            db, imi, sec, names, addrs = self._server_parts(values, secrets, port, name, remote)
            if self._cert_pem:
                p = Path(imi["IGEL_MCP_IMI_CA_FILE"])
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(self._cert_pem, "ascii")
            tokens_raw = ",".join(c["entry"] for c in self._clients)
            done = ss.apply_server(db, imi, sec, int(port), names, tokens_raw,
                                   self._tls[0] if self._tls else None, self._tls[1] if self._tls else None, addrs,
                                   keep=self._cert_paths(), progress=self._progress)
        except Exception as exc:
            lines = [_problem(exc)]
            return {"ok": False, "lines": lines, "log": _log(setup_log(True), "server mode: not finished", lines)}
        for c in self._clients:
            c["isNew"] = False
        self._tls = None
        return {"ok": True, "lines": done, "log": _log(setup_log(True), "server mode: done", done)}

    def _progress(self, step: int, text: str) -> None:
        if self._window is not None:
            try:
                self._window.evaluate_js(f"window.progress({int(step)}, {json.dumps(text)})")
            except Exception:
                pass

    # -- client of an igel-mcp server ------------------------------------------------

    def remote_import(self, passphrase: str = "", browse: bool = False) -> dict[str, Any]:
        """Reads the client file the wizard was started with, or asks for one
        (browse, or when there is none)."""
        if self._open_file is not None and not browse:
            path = str(self._open_file)
        else:
            path = self.browse("client", str(Path.home() / "Downloads"))
            if not path:
                return {"ok": False, "message": ""}
        try:
            data = ss.read_client_file(Path(path).read_text("utf-8-sig"), passphrase or "")
        except ss.PassphraseNeeded as exc:
            return {"ok": False, "need_passphrase": True, "message": str(exc)}
        except (OSError, ValueError) as exc:
            return {"ok": False, "message": str(exc)}
        self._pending["IGEL_MCP_CONNECT_TOKEN"] = data["token"]
        self._remote_ca = data["ca_pem"]
        self._client_file = Path(path)
        return {"ok": True, "url": data["url"], "mode": data["mode"] or "full", "ca": bool(data["ca_pem"]),
                "message": f"Client file read ({data['name'] or 'unnamed'}). Finish stores the token and deletes the file"}

    def _remote_ca_file(self) -> str:
        if self._remote_ca:
            tmp = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False)
            tmp.write(self._remote_ca)
            tmp.close()
            return tmp.name
        return self._values.get("IGEL_MCP_CONNECT_CA_FILE", "")

    def remote_test(self, values: dict[str, str], secrets: dict[str, str]) -> dict[str, Any]:
        sec = self._secrets(secrets)
        url = values.get("IGEL_MCP_CONNECT_URL", "").rstrip("/")
        if url and not url.endswith("/mcp"):
            url += "/mcp"
        user = values.get("IGEL_MCP_CONNECT_UMS_USER", "")
        ums = (user, sec.get("IGEL_MCP_CONNECT_UMS_PASSWORD", "")) if user else None
        return _r(ss.probe(url, sec.get("IGEL_MCP_CONNECT_TOKEN", ""), self._remote_ca_file(), ums))

    def test_database(self, values: dict[str, str], secrets: dict[str, str]) -> dict[str, Any]:
        r = _r(sc.test_database(values, self._secrets(secrets)))
        host = values.get("IGEL_MCP_DB_HOST", "")
        # the dead end of a PC that should be a client: the database does not
        # answer, but an igel-mcp server does on the same host
        if (not r["ok"] and self._role != "server" and not sc.ums_installed_here()
                and values.get("IGEL_MCP_DB_TYPE") != "derby" and ss.runs_server_mode(host)):
            r["server_mode"] = True
            r["message"] += (f"\n\n{host} runs igel-mcp in server mode. This PC does not need the database: "
                             "go Back to the first page and choose \"From an igel-mcp server\", "
                             "with the client file from the igel-mcp admin.")
        return r

    def test_imi(self, values: dict[str, str], secrets: dict[str, str]) -> dict[str, Any]:
        return _r(sc.test_imi(self._with_cert(values), self._secrets(secrets)))

    def db_login(self, values: dict[str, str] | None = None) -> str:
        """The SQL login the wizard creates: this PC's own (mcp_reader_<computer>).
        A login of that kind that is set already is kept. The shared name
        mcp_reader of earlier versions is not reused: its password would be
        shared with every other installation."""
        current = ((values or {}).get("IGEL_MCP_DB_USER") or "").strip()
        if current.startswith("mcp_reader_") and all(c.isalnum() or c == "_" for c in current):
            return current
        return sc.login_name()

    def create_login(self, values: dict[str, str], admin_user: str, admin_password: str,
                     confirmed: bool = False) -> dict[str, Any]:
        login = self.db_login(values)
        if not confirmed:
            try:
                exists = sc.mssql_login_exists(values, admin_user, admin_password, login)
            except Exception as exc:
                return {"ok": False, "message": _problem(exc)}
            if isinstance(exists, sc.Result):
                return _r(exists)
            if exists:
                return {"ok": False, "exists": True, "login": login,
                        "message": f"The login {login} exists already. It is the login of this PC, a new "
                                   "password affects no other igel-mcp. Another PC with the same computer "
                                   "name would share it. Renew the password?"}
        pw = sc.generate_password()
        try:
            r = sc.create_mssql_login(values, admin_user, admin_password, pw, login)
        except Exception as exc:
            return {"ok": False, "message": _problem(exc)}
        if not r.ok:
            return _r(r)
        self._pending["IGEL_MCP_DB_PASSWORD"] = pw
        # the SQL Server has the new password now: store it at once, so igel-mcp keeps
        # working even if the wizard is cancelled before Finish
        if self._store is None:
            return {"ok": True, "login": login,
                    "message": r.message + ". No secret store here, the password is kept "
                                           "for this session only, finish the wizard"}
        try:
            self._store.set("IGEL_MCP_DB_PASSWORD", pw)
        except credstore.StoreError as exc:
            return {"ok": False, "message": f"{r.message}, but storing the new password failed: {exc}"}
        return {"ok": True, "login": login,
                "message": f"{r.message}, new password stored in {self._store.name}"}

    def script(self, db_type: str, schema: str) -> dict[str, Any]:
        from igel_mcp.sqlscripts import render

        try:
            if db_type == "postgres":
                text = render(db_type, schema=schema or None)
            elif db_type == "mssql":
                text = render(db_type, login=sc.login_name())    # this PC's own login
            else:
                text = render(db_type)
        except Exception as exc:
            return {"ok": False, "message": str(exc)}
        return {"ok": True, "text": text}

    def save_script(self, text: str, db_type: str) -> dict[str, Any]:
        path = self.browse("sql", str(Path.home() / f"igel-mcp-{db_type}-reader.sql"), save=True)
        if path:
            Path(path).write_text(text, "utf-8")
        return {"ok": bool(path), "message": path or ""}

    def fetch_certificate(self, url: str) -> dict[str, Any]:
        try:
            info = sc.fetch_certificate(url)
        except Exception as exc:
            return {"ok": False, "message": f"cannot read the certificate: {exc}"}
        self._offered_cert = None if info.trusted_already else info.pem
        if info.trusted_already:
            self._cert_pem = None
        return {"ok": True, "trusted_already": info.trusted_already, "subject": info.subject,
                "issuer": info.issuer, "not_after": info.not_after, "sha256": info.sha256,
                "name_ok": info.name_ok, "names": list(info.names)}

    def trust_certificate(self, accept: bool, settings_path: str) -> dict[str, Any]:
        self._cert_pem = self._offered_cert if accept else None
        if self._role == "server" and self._admin:
            path = ws.data_root() / "config" / "ums-web-ca.pem"     # where the service reads it
        else:
            path = Path(settings_path or self._settings_path).with_name("ums-web-ca.pem")
        return {"ok": accept, "path": str(path)}

    def browse(self, kind: str, current: str, save: bool = False) -> str:
        import webview  # type: ignore[import-not-found]

        types = FILE_TYPES[kind]
        cur = Path(current) if current else Path.home()
        dialog = webview.SAVE_DIALOG if (save or kind == "env") else webview.OPEN_DIALOG
        if kind == "client" and not save and cur.is_dir():
            cur = cur / "x"
        result = self._window.create_file_dialog(dialog, directory=str(cur.parent),
                                                save_filename=cur.name, file_types=types)
        if not result:
            return ""
        return os.path.normpath(result if isinstance(result, str) else result[0])

    def entry(self, client_id: str, settings_path: str, remote: bool = False) -> dict[str, Any]:
        """The igel entry one AI app gets, to show before anything is written."""
        try:
            text = ai.entry_preview(ai.by_id(client_id), sc.igel_mcp_command(), Path(settings_path).expanduser(),
                                    ["connect"] if remote else None)
        except Exception as exc:
            return {"ok": False, "text": _problem(exc)}
        return {"ok": True, "text": text}

    def summary(self, values: dict[str, str], secrets: dict[str, str], settings_path: str,
                clients: dict[str, str] | None) -> dict[str, Any]:
        clients = self._chosen(clients)
        values = self._with_cert(values, settings_path)
        lines = [f"Settings file: {settings_path}"]
        lines += [f"  {k}={v}" for k, v in sorted(values.items()) if v]
        stored = [k for k, v in self._secrets(secrets).items() if v]
        if stored:
            lines.append(f"Secret store ({self._store.name if self._store else 'none'}): {', '.join(stored)}")
        if self._cert_pem:
            lines.append(f"Trusted UMS certificate: {values['IGEL_MCP_IMI_CA_FILE']}")
        for cid, path in clients.items():
            lines.append(f"{ai.by_id(cid).name}: entry 'igel' in {path}")
        if not clients:
            lines.append("AI apps: none changed")
        if self._moves(settings_path):
            still = self._still_used(clients)
            if still:
                lines.append(f"Old settings file {self._source_path} stays, {', '.join(still)} still uses it")
            else:
                lines.append(f"Old settings file {self._source_path} is moved here and removed")
        return {"lines": lines}

    def finish(self, values: dict[str, str], secrets: dict[str, str], settings_path: str,
               clients: dict[str, str] | None) -> dict[str, Any]:
        clients = self._chosen(clients)
        path = Path(settings_path).expanduser()
        try:
            extra: list[str] | None = None
            if values.get("IGEL_MCP_CONNECT_URL"):
                extra = ["connect"]
                if self._remote_ca:
                    ca = path.with_name("igel-mcp-server-ca.pem")
                    ca.parent.mkdir(parents=True, exist_ok=True)
                    ca.write_text(self._remote_ca, "ascii")
                    values["IGEL_MCP_CONNECT_CA_FILE"] = str(ca)
                elif self._values.get("IGEL_MCP_CONNECT_CA_FILE"):
                    values["IGEL_MCP_CONNECT_CA_FILE"] = self._values["IGEL_MCP_CONNECT_CA_FILE"]
            else:
                values = self._with_cert(values, str(path))
                if self._cert_pem:
                    values["IGEL_MCP_IMI_CA_FILE"] = str(sc.save_certificate(self._cert_pem, path))
            self._progress(2, "Passwords to the secret store")
            done = sc.apply(values, self._secrets(secrets), path, self._store,
                            {k: Path(v).expanduser() for k, v in clients.items()}, extra)
            self._progress(3, "AI apps")
            if extra and self._client_file and self._client_file.is_file():
                self._client_file.unlink()
                done.append(f"client file {self._client_file} deleted, the token is in the secret store")
                self._client_file = None
            if self._moves(str(path)) and self._source_path:
                still = self._still_used(clients)
                done += sc.move_settings(self._source_path, path, values, remove_old=not still)
                if still:
                    done.append(f"old settings file {self._source_path} kept, {', '.join(still)} still uses it")
                else:
                    self._source_path = path
        except Exception as exc:
            lines = [_problem(exc)]
            return {"ok": False, "lines": lines, "log": _log(setup_log(False), "setup: not finished", lines)}
        return {"ok": True, "lines": done, "log": _log(setup_log(False), "setup: done", done)}

    def remove_apps(self, clients: dict[str, str] | None) -> dict[str, Any]:
        """Take the igel entry out of the given AI apps again (the page sends
        every app it lists). Settings file and stored passwords stay,
        igel-mcp cleanup --data removes those."""
        try:
            done = sc.remove_from_apps({k: Path(v).expanduser() for k, v in self._chosen(clients).items()})
        except Exception as exc:
            lines = [_problem(exc)]
            _log(setup_log(False), "remove from AI apps: not finished", lines)
            return {"ok": False, "message": lines[0]}
        if not done:
            return {"ok": True, "message": "No AI app has an igel-mcp entry, nothing changed."}
        _log(setup_log(False), "remove from AI apps: done", done)
        return {"ok": True, "message": "\n".join(done) + "\nAll apps above are switched off now, so Finish will not add "
                                                             "igel-mcp again. Close this window with Cancel, or switch an "
                                                             "app on to add it back. Start the AI apps again to see the change."}

    def settings_preview(self, values: dict[str, str], settings_path: str) -> dict[str, Any]:
        """The settings file as Finish will write it, to show before anything is written."""
        try:
            shown = dict(values)
            if shown.get("IGEL_MCP_CONNECT_URL"):
                if self._remote_ca:
                    shown["IGEL_MCP_CONNECT_CA_FILE"] = str(Path(settings_path).with_name("igel-mcp-server-ca.pem"))
                elif self._values.get("IGEL_MCP_CONNECT_CA_FILE"):
                    shown["IGEL_MCP_CONNECT_CA_FILE"] = self._values["IGEL_MCP_CONNECT_CA_FILE"]
            else:
                shown = self._with_cert(shown, settings_path)
            text = sc.render_settings({k: v for k, v in shown.items() if k not in credstore.SECRET_KEYS})
        except Exception as exc:
            return {"ok": False, "text": _problem(exc)}
        return {"ok": True, "text": text.strip()}

    def close(self) -> None:
        if self._window is not None:
            self._window.destroy()


def _problem(exc: BaseException) -> str:
    """An error for the page. Errors igel-mcp raises on purpose carry a message written for the admin,
    they are shown as they are. Anything unexpected keeps its type in front, that helps a bug report."""
    expected = (ws.ServiceError, ValueError, RuntimeError, OSError)
    plain = isinstance(exc, expected) and type(exc).__name__ in ("ServiceError", "ValueError", "RuntimeError")
    return str(exc) if plain and str(exc) else f"{type(exc).__name__}: {exc}"


def _to_clipboard(text: str) -> None:
    """Windows clipboard through clip.exe, the text goes in on stdin, never on the command line."""
    subprocess.run(["clip.exe"], input=text.encode("ascii", "replace"), check=True, timeout=10,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _service_state() -> str:
    try:
        return ws.status().split(":", 1)[1].strip()
    except Exception:
        return ""


def _firewall_remote() -> str:
    """RemoteIP of the igel-mcp firewall rule, to show what is set."""
    try:
        r = ss._run(["netsh", "advfirewall", "firewall", "show", "rule", f"name={ss.FIREWALL_RULE}"])
    except OSError:
        return ""
    for line in r.stdout.splitlines():
        key, _, value = line.partition(":")
        if key.strip().lower() == "remoteip":
            return ", ".join(v.split("/")[0] if v.endswith("/255.255.255.255") else v
                             for v in value.strip().split(","))
    return ""


def main() -> None:
    import sys

    import webview  # type: ignore[import-not-found]

    if "--cleanup-apps" in sys.argv[1:] or "--cleanup-server" in sys.argv[1:]:
        # called by the uninstaller, no window: this exe has no console, so nothing flashes up
        from igel_mcp import cleanup
        try:
            done = (cleanup.server() if "--cleanup-server" in sys.argv[1:] else cleanup.apps())
            log = setup_log("--cleanup-server" in sys.argv[1:])
            if done and log.parent.is_dir():      # never create a folder just for this line
                _log(log, "uninstall", done)
        except Exception:
            pass                 # an uninstall must never fail on the cleanup
        return
    files = [a for a in sys.argv[1:] if a.lower().endswith(".igelmcp")]
    api = Api(role="server" if "--server" in sys.argv[1:] else "local", accepted="--accepted" in sys.argv[1:],
              open_file=files[0] if files else "")
    # as tall as the screen allows (up to 900), so the first page needs no scrollbar
    height = 740
    try:
        screen_h = int(webview.screens[0].height)
        height = max(640, min(900, screen_h - 90))
    except Exception:
        pass
    api._window = webview.create_window("Configure igel-mcp", url=str(UI_DIR / "index.html"),
                                       js_api=api, width=1000, height=height, min_size=(880, 600),
                                       background_color="#202020" if _dark() else "#f3f3f3")
    webview.start(gui="edgechromium" if os.name == "nt" else None, private_mode=True)


if __name__ == "__main__":
    main()
