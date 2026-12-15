"""Microsoft SQL Server backend (UMS external database on SQL Server or Azure
SQL Managed Instance).

Connects through the Microsoft ODBC driver (pyodbc), with a SQL login or with
Windows authentication as the account igel-mcp runs under. SQL Server has no
read-only session default, read-only comes from permissions: the login has
db_datareader plus DENY SELECT on the secret columns
(sql/mssql_mcp_reader.sql). On top of that the connection asks for
ApplicationIntent=ReadOnly, every statement runs in a transaction that is
rolled back, and the SQL guard lets one SELECT through.

The built-in queries are the portable ones shared with Derby. The UMS database
uses a case-insensitive collation, lower-case table and column names work.
"""

from __future__ import annotations

import json
import math
import re
from typing import Any

from igel_mcp.config import DbConfig
from igel_mcp.db.base import Backend, DatabaseError, QueryResult, bind, check_identifier

DEFAULT_DRIVER = "ODBC Driver 18 for SQL Server"
# IN (:list) becomes IN (SELECT value FROM OPENJSON(?)), one parameter instead
# of one per value: SQL Server takes at most 2100 parameters per statement
_LIST_IN = re.compile(r"\bIN\s*\(\s*:([a-z_][a-z0-9_]*)\s*\)", re.IGNORECASE)
# [Microsoft][ODBC Driver 18 for SQL Server][SQL Server]text (230) (SQLExecDirectW)
_ODBC_MESSAGE = re.compile(r"^(?:\s*\[[^\]]*\])*\s*(.*?)\s*\(\d+\)(?:\s*\(SQL\w+\))?", re.DOTALL)
_ODBC_PREFIX = re.compile(r"^(?:\s*\[[^\]]*\])+\s*")

# -- catalog ------------------------------------------------------------------

_FULL = "QUOTENAME(s.name) + '.' + QUOTENAME(o.name)"
_COL_DENIED = f"HAS_PERMS_BY_NAME({_FULL}, 'OBJECT', 'SELECT', c.name, 'COLUMN') = 0"

LIST_TABLES = f"""
SELECT LOWER(o.name) AS table_name,
       CASE o.type WHEN 'V' THEN 'view' ELSE 'table' END AS kind,
       pr.n AS approx_rows,
       CAST(CASE WHEN lc.n = 0 THEN 1 ELSE 0 END AS bit) AS fully_readable,
       lc.n AS locked_columns
FROM sys.objects o
JOIN sys.schemas s ON s.schema_id = o.schema_id
OUTER APPLY (SELECT SUM(p.rows) AS n FROM sys.partitions p
             WHERE p.object_id = o.object_id AND p.index_id IN (0, 1)) pr
CROSS APPLY (SELECT COUNT(*) AS n FROM sys.columns c
             WHERE c.object_id = o.object_id AND {_COL_DENIED}) lc
WHERE s.name = :schema AND o.type IN ('U', 'V')
ORDER BY 1
"""

TABLE_NAME = """
SELECT o.name FROM sys.objects o JOIN sys.schemas s ON s.schema_id = o.schema_id
WHERE s.name = :schema AND o.name = :table AND o.type IN ('U', 'V')
"""

_COLUMNS = f"""
SELECT LOWER(o.name) AS table_name, LOWER(c.name) AS column_name, LOWER(t.name) AS type_name,
       c.max_length, c.precision, c.scale, c.is_nullable AS nullable,
       CAST(CASE WHEN {_COL_DENIED} THEN 0 ELSE 1 END AS bit) AS readable
FROM sys.columns c
JOIN sys.objects o ON o.object_id = c.object_id
JOIN sys.schemas s ON s.schema_id = o.schema_id
JOIN sys.types t ON t.user_type_id = c.user_type_id
WHERE s.name = :schema AND o.type IN ('U', 'V')
"""

TABLE_COLUMNS = _COLUMNS + " AND o.name = :table ORDER BY c.column_id"
FIND_COLUMNS = (_COLUMNS + " AND (c.name LIKE :pattern OR o.name LIKE :pattern)"
                " ORDER BY o.name, c.column_id")

KEYS = """
SELECT LOWER(kc.name) AS name, kc.type AS ktype, LOWER(c.name) AS col
FROM sys.key_constraints kc
JOIN sys.index_columns ic ON ic.object_id = kc.parent_object_id AND ic.index_id = kc.unique_index_id
JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
WHERE kc.parent_object_id = OBJECT_ID(:full)
ORDER BY kc.type, kc.name, ic.key_ordinal
"""

FOREIGN_KEYS = """
SELECT LOWER(fk.name) AS name,
       CASE WHEN fk.parent_object_id = OBJECT_ID(:full) THEN 'outgoing' ELSE 'incoming' END AS direction,
       LOWER(OBJECT_NAME(fk.parent_object_id)) AS from_table,
       LOWER(OBJECT_NAME(fk.referenced_object_id)) AS to_table,
       LOWER(pc.name) AS from_col, LOWER(rc.name) AS to_col
FROM sys.foreign_keys fk
JOIN sys.foreign_key_columns fkc ON fkc.constraint_object_id = fk.object_id
JOIN sys.columns pc ON pc.object_id = fkc.parent_object_id AND pc.column_id = fkc.parent_column_id
JOIN sys.columns rc ON rc.object_id = fkc.referenced_object_id AND rc.column_id = fkc.referenced_column_id
WHERE fk.parent_object_id = OBJECT_ID(:full) OR fk.referenced_object_id = OBJECT_ID(:full)
ORDER BY 2 DESC, 1, fkc.constraint_column_id
"""


def _brace(value: str) -> str:
    """An ODBC connection string value in braces, safe for ; = and }."""
    return "{" + value.replace("}", "}}") + "}"


def connection_string(cfg: DbConfig) -> str:
    # host\\instance goes through the SQL Browser, a port does not apply then
    server = cfg.host if "\\" in cfg.host else f"tcp:{cfg.host},{cfg.port}"
    parts = [
        ("Driver", _brace(cfg.odbc_driver or DEFAULT_DRIVER)),
        ("Server", server),
        ("Database", _brace(cfg.name)),
        ("Encrypt", cfg.encrypt),
        ("TrustServerCertificate", "yes" if cfg.trust_server_cert else "no"),
        ("ApplicationIntent", "ReadOnly"),
        ("APP", "igel-mcp"),
    ]
    if cfg.auth == "windows":
        parts.append(("Trusted_Connection", "yes"))
    else:
        parts += [("UID", _brace(cfg.user)), ("PWD", _brace(cfg.password))]
    return ";".join(f"{k}={v}" for k, v in parts)


def bind_mssql(query: str, params: dict[str, Any]) -> tuple[str, list[Any]]:
    """bind() with lists passed as one JSON parameter for IN (...)."""
    p = dict(params)

    def repl(m: re.Match[str]) -> str:
        key = m.group(1)
        value = p.get(key)
        if not isinstance(value, (list, tuple, set)):
            return m.group(0)
        values = sorted(value) if isinstance(value, set) else list(value)
        p[key + "__json"] = json.dumps(values, default=str)
        return f"IN (SELECT value FROM OPENJSON(:{key}__json))"

    return bind(_LIST_IN.sub(repl, query), p)


def like_pattern(keyword: str) -> str:
    """%keyword% with the T-SQL LIKE wildcards in the keyword escaped."""
    kw = keyword.replace("[", "[[]").replace("%", "[%]").replace("_", "[_]")
    return f"%{kw}%"


def type_text(rec: dict[str, Any]) -> str:
    t = rec["type_name"]
    length = rec["max_length"]
    if t in ("varchar", "char", "varbinary", "binary", "nvarchar", "nchar"):
        if length == -1:
            return f"{t}(max)"
        return f"{t}({length // 2 if t.startswith('n') else length})"
    if t in ("decimal", "numeric"):
        return f"{t}({rec['precision']},{rec['scale']})"
    return t


def _quote(name: str) -> str:
    return "[" + name.replace("]", "]]") + "]"


class MssqlBackend(Backend):
    dialect = "tsql"
    display_name = "Microsoft SQL Server (T-SQL: TOP n instead of LIMIT, case-insensitive names)"
    product_name = "Microsoft SQL Server"
    column_lock = True

    def __init__(self, cfg: DbConfig) -> None:
        super().__init__(cfg)
        self.schema = check_identifier(cfg.schema, "schema")
        from igel_mcp.db.portable_queries import _SQL_INTERNAL

        # T-SQL selects without FROM, Derby needs its dummy table
        self.query_overrides = {
            "summary_counts": _SQL_INTERNAL["summary_counts"].replace("FROM SYSIBM.SYSDUMMY1", ""),
        }

    # -- connection -------------------------------------------------------

    def _connect(self) -> Any:
        try:
            import pyodbc
        except ImportError:
            raise DatabaseError("the SQL Server backend needs pyodbc and the Microsoft ODBC "
                                "Driver 18 for SQL Server, install igel-mcp[mssql]") from None
        try:
            conn = pyodbc.connect(connection_string(self.cfg), autocommit=False, timeout=10)
        except pyodbc.Error as exc:
            raise DatabaseError(connect_hint(_message(exc), self.cfg)) from None
        conn.timeout = max(1, math.ceil(self.cfg.statement_timeout_ms / 1000))
        return conn

    def _execute(self, query: Any, params: dict[str, Any], max_rows: int
                 ) -> tuple[list[str], list[list[Any]], bool]:
        import pyodbc

        sql, args = bind_mssql(str(query), params) if params else (str(query), [])
        conn = self._connect()
        try:
            cur = conn.cursor()
            if args:
                cur.execute(sql, args)
            else:
                cur.execute(sql)
            if cur.description is None:
                return [], [], False
            columns = [str(d[0]).lower() for d in cur.description]
            rows = [list(r) for r in cur.fetchmany(max_rows + 1)]
        except pyodbc.Error as exc:
            raise _translate(exc, self.cfg.statement_timeout_ms) from None
        finally:
            try:
                conn.rollback()
            finally:
                conn.close()
        truncated = len(rows) > max_rows
        return columns, rows[:max_rows], truncated

    # -- catalog ----------------------------------------------------------

    def _table(self, table: str) -> str:
        name = check_identifier(table, "table name")
        res = self.run(TABLE_NAME, {"schema": self.schema, "table": name}, max_rows=1)
        if not res.rows:
            raise DatabaseError(f"table {name!r} not found in schema {self.schema!r}")
        return str(res.rows[0][0])

    def list_tables(self) -> QueryResult:
        res = self.run(LIST_TABLES, {"schema": self.schema}, max_rows=self.CATALOG_ROWS)
        res.notes.append("approx_rows from sys.partitions, secret columns are locked by DENY SELECT.")
        return res

    def describe_table(self, table: str) -> dict[str, Any]:
        name = self._table(table)
        full = f"{_quote(self.schema)}.{_quote(name)}"
        cols = self.run(TABLE_COLUMNS, {"schema": self.schema, "table": name},
                        max_rows=self.CATALOG_ROWS).as_records()
        keys = self.run(KEYS, {"full": full}, max_rows=self.CATALOG_ROWS).as_records()
        fks = self.run(FOREIGN_KEYS, {"full": full}, max_rows=self.CATALOG_ROWS).as_records()
        constraints: list[dict[str, Any]] = []
        grouped: dict[str, dict[str, Any]] = {}
        for k in keys:
            g = grouped.setdefault(k["name"], {"kind": "primary key" if k["ktype"].strip() == "PK"
                                               else "unique", "cols": []})
            g["cols"].append(k["col"])
        for kname, g in grouped.items():
            word = "PRIMARY KEY" if g["kind"] == "primary key" else "UNIQUE"
            constraints.append({"name": kname, "kind": g["kind"],
                                "definition": f"{word} ({', '.join(g['cols'])})",
                                "direction": "outgoing", "from_table": name.lower()})
        fk_grouped: dict[tuple[str, str], dict[str, Any]] = {}
        for f in fks:
            g = fk_grouped.setdefault((f["name"], f["direction"]),
                                      {**f, "from_cols": [], "to_cols": []})
            g["from_cols"].append(f["from_col"])
            g["to_cols"].append(f["to_col"])
        for (fname, direction), g in fk_grouped.items():
            constraints.append({"name": fname, "kind": "foreign key",
                                "definition": f"FOREIGN KEY ({', '.join(g['from_cols'])}) REFERENCES "
                                              f"{g['to_table']}({', '.join(g['to_cols'])})",
                                "direction": direction, "from_table": g["from_table"]})
        return {
            "table": name.lower(),
            "schema": self.schema,
            "columns": [{"column_name": c["column_name"], "data_type": type_text(c),
                         "nullable": bool(c["nullable"]), "readable": bool(c["readable"])}
                        for c in cols],
            "constraints": constraints,
        }

    def find_columns(self, keyword: str) -> QueryResult:
        kw = (keyword or "").strip()
        if not kw or len(kw) > 60:
            raise DatabaseError("keyword must be 1 to 60 characters")
        recs = self.run(FIND_COLUMNS, {"schema": self.schema, "pattern": like_pattern(kw)},
                        max_rows=self.CATALOG_ROWS).as_records()
        rows = [[r["table_name"], r["column_name"], type_text(r), bool(r["readable"])] for r in recs]
        return QueryResult(["table_name", "column_name", "data_type", "readable"], rows[:500],
                           truncated=len(rows) > 500)

    def sample_rows(self, table: str, limit: int) -> QueryResult:
        desc = self.describe_table(table)
        name = desc["table"]
        readable = [c["column_name"] for c in desc["columns"] if c["readable"]]
        locked = [c["column_name"] for c in desc["columns"] if not c["readable"]]
        if not readable:
            raise DatabaseError(f"no readable columns in {desc['table']!r}")
        n = min(int(limit), 50)
        sql = (f"SELECT TOP ({n}) " + ", ".join(_quote(c) for c in readable) +
               f" FROM {_quote(self.schema)}.{_quote(name)}")
        res = self.run(sql, max_rows=n, table=desc["table"])
        if locked:
            res.notes.append("Locked for secrets, not shown: " + ", ".join(locked))
        return res

    def known_sql(self, name: str) -> str:
        from igel_mcp.db.portable_queries import QUERIES, sql_for

        if name not in QUERIES or callable(QUERIES[name]):
            raise DatabaseError(f"query {name!r} has no SQL text")
        return sql_for(self, name)

    def known(self, name: str, params: dict[str, Any] | None = None,
              max_rows: int | None = None) -> QueryResult:
        from igel_mcp.db.portable_queries import QUERIES, sql_for

        if name not in QUERIES:
            raise DatabaseError(f"unknown query {name!r}")
        query = QUERIES[name]
        if callable(query):
            return query(self, params or {}, max_rows)
        return self.run(sql_for(self, name), params or {}, max_rows=max_rows)


def connect_hint(detail: str, cfg: DbConfig) -> str:
    """A failed SQL Server connection in plain words, the driver's reason in brackets."""
    low = detail.lower()
    where = cfg.host if "\\" in cfg.host else f"{cfg.host}:{cfg.port}"
    if "login failed" in low:
        who = "the Windows account igel-mcp runs as" if cfg.auth == "windows" else repr(cfg.user)
        hint = (f"SQL Server refused the login of {who}: check IGEL_MCP_DB_USER and IGEL_MCP_DB_PASSWORD, "
                f"and that the login may open database {cfg.name!r} (IGEL_MCP_DB_NAME)")
    elif "certificate" in low:
        hint = ("the SQL Server certificate is not trusted on this machine: give SQL Server a certificate "
                "from a CA this machine trusts, or for a lab set IGEL_MCP_DB_TRUST_SERVER_CERT=true")
    elif "data source name not found" in low or "can't open lib" in low:
        hint = (f"the ODBC driver {cfg.odbc_driver or DEFAULT_DRIVER!r} is not installed: install the "
                "Microsoft ODBC Driver 18 for SQL Server, or name another one in IGEL_MCP_ODBC_DRIVER")
    elif "no such host" in low or "could not resolve" in low:
        hint = f"cannot resolve {cfg.host!r}: check IGEL_MCP_DB_HOST"
    elif "timed out" in low or "timeout" in low:
        hint = (f"no answer from {where}: check IGEL_MCP_DB_HOST and IGEL_MCP_DB_PORT, that SQL Server "
                "accepts TCP connections, and firewalls")
    else:
        return f"cannot connect to SQL Server at {where}: {detail}"
    return f"cannot connect to SQL Server: {hint} ({detail})"


def _message(exc: BaseException) -> str:
    args = getattr(exc, "args", ())
    text = str(args[1] if len(args) > 1 else exc).strip()
    m = _ODBC_MESSAGE.match(text)
    out = m.group(1) if m else _ODBC_PREFIX.sub("", text)
    out = out.strip().splitlines()[0] if out.strip() else ""
    return out or type(exc).__name__


def _translate(exc: BaseException, timeout_ms: int) -> DatabaseError:
    args = getattr(exc, "args", ())
    state = str(args[0]) if args else ""
    msg = _message(exc)
    low = msg.lower()
    if "permission was denied" in low:
        if low.startswith("the select permission"):
            return DatabaseError("permission denied. The read-only login cannot read this table "
                                 f"or column, secret columns are locked: {msg}")
        return DatabaseError(f"write attempt blocked, the login has read permissions only: {msg}")
    if state == "HYT00" or "query timeout expired" in low:
        return DatabaseError(f"query cancelled after {timeout_ms} ms (statement timeout)")
    if state.startswith("08"):
        return DatabaseError(f"SQL Server connection error: {msg}")
    if "incorrect syntax" in low:
        return DatabaseError(f"database error ({state}): {msg} T-SQL hint: TOP n instead of LIMIT, "
                             "LIKE instead of ILIKE (names and values compare case-insensitively), "
                             "CAST instead of ::")
    return DatabaseError(f"database error ({state or 'unknown'}): {msg}")
