"""Settings from environment variables. No secrets in code or files in the repo."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

SUPPORTED_DB_TYPES = ("postgres", "derby", "mssql")
DEFAULT_PORTS = {"postgres": 5432, "derby": 1528, "mssql": 1433}
DB_TYPE_ALIASES = {"sqlserver": "mssql", "sql_server": "mssql", "postgresql": "postgres"}
MSSQL_ENCRYPT = ("yes", "no", "strict", "mandatory", "optional")


class ConfigError(ValueError):
    """Raised when a required setting is missing or invalid."""


def _int(name: str, default: int, minimum: int, maximum: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a whole number, got {raw!r}") from exc
    if not minimum <= value <= maximum:
        raise ConfigError(f"{name} must be between {minimum} and {maximum}, got {value}")
    return value


@dataclass(frozen=True)
class DbConfig:
    db_type: str
    host: str
    port: int
    name: str
    user: str
    password: str
    schema: str
    sslmode: str
    max_rows: int
    statement_timeout_ms: int
    java_home: str = ""
    derby_classpath: str = ""
    auth: str = "sql"             # mssql: sql or windows
    odbc_driver: str = ""         # mssql: ODBC driver name
    encrypt: str = "yes"          # mssql: Encrypt= of the ODBC driver
    trust_server_cert: bool = False

    def __repr__(self) -> str:  # never show the password
        return (
            f"DbConfig(db_type={self.db_type!r}, host={self.host!r}, port={self.port}, "
            f"name={self.name!r}, user={self.user!r}, auth={self.auth!r}, schema={self.schema!r}, "
            f"sslmode={self.sslmode!r}, max_rows={self.max_rows}, "
            f"statement_timeout_ms={self.statement_timeout_ms})"
        )


def load_env_file() -> None:
    """Read IGEL_MCP_ENV_FILE (KEY=value lines) into the environment, then the
    secrets from the secret store (see credstore).

    Keeps passwords out of the MCP client config. Variables already set in
    the environment win over the file, the file wins over the store. Nothing
    in the file is interpreted, quotes included.
    """
    path = os.environ.get("IGEL_MCP_ENV_FILE", "").strip()
    if path:
        try:
            text = Path(path).expanduser().read_text("utf-8-sig")
        except OSError as exc:
            raise ConfigError(f"cannot read IGEL_MCP_ENV_FILE {path!r}: {exc.strerror}") from None
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if key.startswith("IGEL_MCP_") and key != "IGEL_MCP_ENV_FILE":
                os.environ.setdefault(key, value.strip())
    from igel_mcp.credstore import StoreError, fill_environment

    try:
        fill_environment()
    except StoreError as exc:
        raise ConfigError(str(exc)) from None


def load_db_config() -> DbConfig | None:
    """Return the database settings, or None when no database is configured."""
    load_env_file()
    db_type = os.environ.get("IGEL_MCP_DB_TYPE", "postgres").strip().lower()
    db_type = DB_TYPE_ALIASES.get(db_type, db_type)
    host = os.environ.get("IGEL_MCP_DB_HOST", "").strip()
    if not host and db_type == "derby":
        host = "localhost"   # the embedded Derby network server listens on localhost only
    if not host:
        return None
    if db_type not in SUPPORTED_DB_TYPES:
        raise ConfigError(
            f"IGEL_MCP_DB_TYPE {db_type!r} is not supported yet, use one of {SUPPORTED_DB_TYPES}"
        )
    auth = os.environ.get("IGEL_MCP_DB_AUTH", "sql").strip().lower() or "sql"
    if auth not in ("sql", "windows"):
        raise ConfigError(f"IGEL_MCP_DB_AUTH must be sql or windows, got {auth!r}")
    if auth == "windows" and db_type != "mssql":
        raise ConfigError("IGEL_MCP_DB_AUTH=windows works with IGEL_MCP_DB_TYPE=mssql only")
    encrypt = os.environ.get("IGEL_MCP_DB_ENCRYPT", "yes").strip().lower() or "yes"
    if db_type == "mssql" and encrypt not in MSSQL_ENCRYPT:
        raise ConfigError(f"IGEL_MCP_DB_ENCRYPT must be one of {MSSQL_ENCRYPT}, got {encrypt!r}")
    user = os.environ.get("IGEL_MCP_DB_USER", "").strip()
    password = os.environ.get("IGEL_MCP_DB_PASSWORD", "")
    name = os.environ.get("IGEL_MCP_DB_NAME", "").strip() or ("rmdb" if db_type == "derby" else "")
    needed = [("IGEL_MCP_DB_NAME", name)]
    if auth == "sql":   # Windows authentication uses the account igel-mcp runs as
        needed = [("IGEL_MCP_DB_USER", user), ("IGEL_MCP_DB_PASSWORD", password)] + needed
    missing = [n for n, v in needed if not v]
    if missing:
        raise ConfigError("missing settings: " + ", ".join(missing))
    return DbConfig(
        db_type=db_type,
        host=host,
        port=_int("IGEL_MCP_DB_PORT", DEFAULT_PORTS[db_type], 1, 65535),
        name=name,
        user=user,
        password=password,
        schema=os.environ.get("IGEL_MCP_DB_SCHEMA", "rmlogin").strip() or "rmlogin",
        sslmode=os.environ.get("IGEL_MCP_DB_SSLMODE", "prefer").strip() or "prefer",
        max_rows=_int("IGEL_MCP_MAX_ROWS", 200, 1, 5000),
        statement_timeout_ms=_int("IGEL_MCP_STATEMENT_TIMEOUT_MS", 15000, 100, 300000),
        java_home=os.environ.get("IGEL_MCP_JAVA_HOME", "").strip(),
        derby_classpath=os.environ.get("IGEL_MCP_DERBY_CLASSPATH", "").strip(),
        auth=auth,
        odbc_driver=os.environ.get("IGEL_MCP_ODBC_DRIVER", "").strip(),
        encrypt=encrypt,
        trust_server_cert=os.environ.get("IGEL_MCP_DB_TRUST_SERVER_CERT", "").strip().lower()
        in ("1", "true", "yes"),
    )


@dataclass(frozen=True)
class ImiConfig:
    url: str          # https://host:8443, without /umsapi/v3
    user: str
    password: str
    ca_file: str
    timeout_s: int
    max_rows: int

    @property
    def base_url(self) -> str:
        return self.url + "/umsapi/v3/"

    def __repr__(self) -> str:  # never show the password
        return (f"ImiConfig(url={self.url!r}, user={self.user!r}, ca_file={self.ca_file!r}, "
                f"timeout_s={self.timeout_s}, max_rows={self.max_rows})")


def load_imi_config(require_account: bool = True) -> ImiConfig | None:
    """Return the IMI settings, or None when no IMI is configured.
    require_account=False: the server's own IMI account may be missing, for a
    server whose IMI clients each send their own UMS account."""
    load_env_file()
    url = os.environ.get("IGEL_MCP_IMI_URL", "").strip().rstrip("/")
    if not url:
        return None
    for suffix in ("/umsapi/v3", "/umsapi"):
        if url.lower().endswith(suffix):
            url = url[: -len(suffix)]
    if not url.lower().startswith("https://"):
        raise ConfigError("IGEL_MCP_IMI_URL must start with https:// (the IMI runs on TCP 8443)")
    user = os.environ.get("IGEL_MCP_IMI_USER", "").strip()
    password = os.environ.get("IGEL_MCP_IMI_PASSWORD", "")
    if (not user or not password) and require_account:
        raise ConfigError("IGEL_MCP_IMI_USER and IGEL_MCP_IMI_PASSWORD are required with IGEL_MCP_IMI_URL")
    ca_file = os.environ.get("IGEL_MCP_IMI_CA_FILE", "").strip()
    if ca_file and not Path(ca_file).expanduser().is_file():
        raise ConfigError(f"IGEL_MCP_IMI_CA_FILE {ca_file!r} not found")
    return ImiConfig(
        url=url,
        user=user,
        password=password,
        ca_file=str(Path(ca_file).expanduser()) if ca_file else "",
        timeout_s=_int("IGEL_MCP_IMI_TIMEOUT_S", 30, 5, 300),
        max_rows=_int("IGEL_MCP_MAX_ROWS", 200, 1, 5000),
    )
