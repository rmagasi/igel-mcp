"""PostgreSQL backend (UMS external database on PostgreSQL or Aurora PostgreSQL)."""

from __future__ import annotations

from typing import Any

import psycopg
from psycopg import errors, sql

from igel_mcp.config import DbConfig
from igel_mcp.db.base import Backend, DatabaseError, QueryResult, check_identifier
from igel_mcp.db.postgres_queries import QUERIES


class PostgresBackend(Backend):
    dialect = "postgres"
    display_name = "PostgreSQL"

    def __init__(self, cfg: DbConfig) -> None:
        super().__init__(cfg)
        self.schema = check_identifier(cfg.schema, "schema")

    def _connect(self) -> psycopg.Connection:
        options = (
            "-c default_transaction_read_only=on "
            f"-c statement_timeout={self.cfg.statement_timeout_ms} "
            "-c idle_in_transaction_session_timeout=60000 "
            f"-c search_path={self.schema}"
        )
        try:
            conn = psycopg.connect(
                host=self.cfg.host, port=self.cfg.port, dbname=self.cfg.name,
                user=self.cfg.user, password=self.cfg.password, sslmode=self.cfg.sslmode,
                connect_timeout=10, application_name="igel-mcp", options=options,
            )
        except psycopg.OperationalError as exc:
            raise DatabaseError(connect_hint(_first_line(exc), self.cfg)) from None
        conn.read_only = True
        return conn

    def _execute(self, query: Any, params: dict[str, Any], max_rows: int
                 ) -> tuple[list[str], list[list[Any]], bool]:
        conn = self._connect()
        try:
            # A server-side cursor for queries, so only the rows up to the cap
            # leave the database. A plain cursor would load the whole result
            # into igel-mcp first (120,000 login rows in the fleet test).
            text = query if isinstance(query, str) else ""
            streamed = not text or text.lstrip().lower().startswith(("select", "with", "("))
            with (conn.cursor(name="igel_mcp") if streamed else conn.cursor()) as cur:
                cur.execute(query, params or None)
                if cur.description is None:
                    return [], [], False
                columns = [d.name for d in cur.description]
                rows = [list(r) for r in cur.fetchmany(max_rows + 1)]
        except errors.InsufficientPrivilege as exc:
            raise DatabaseError(
                "permission denied. The read-only role cannot read this table or column, "
                f"secret columns are locked: {_first_line(exc)}"
            ) from None
        except errors.QueryCanceled:
            raise DatabaseError(
                f"query cancelled after {self.cfg.statement_timeout_ms} ms (statement timeout)"
            ) from None
        except errors.ReadOnlySqlTransaction:
            raise DatabaseError("write attempt blocked, the session is read-only") from None
        except psycopg.Error as exc:
            raise DatabaseError(f"database error: {_first_line(exc)}") from None
        finally:
            conn.rollback()
            conn.close()
        truncated = len(rows) > max_rows
        return columns, rows[:max_rows], truncated

    # -- catalog ---------------------------------------------------------

    def _table_exists(self, table: str) -> str:
        name = check_identifier(table, "table name")
        res = self.run(
            "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE n.nspname = %(schema)s AND c.relname = %(table)s AND c.relkind IN ('r','v','p','m')",
            {"schema": self.schema, "table": name}, max_rows=1,
        )
        if not res.rows:
            raise DatabaseError(f"table {name!r} not found in schema {self.schema!r}")
        return name

    def list_tables(self) -> QueryResult:
        return self.run(
            """
            SELECT c.relname AS table_name,
                   CASE c.relkind WHEN 'v' THEN 'view' ELSE 'table' END AS kind,
                   COALESCE(s.n_live_tup, GREATEST(c.reltuples, 0))::bigint AS approx_rows,
                   has_table_privilege(c.oid, 'SELECT') AS fully_readable,
                   (SELECT count(*) FROM pg_attribute a
                     WHERE a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped
                       AND NOT has_column_privilege(c.oid, a.attnum, 'SELECT')) AS locked_columns
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            LEFT JOIN pg_stat_user_tables s ON s.relid = c.oid
            WHERE n.nspname = %(schema)s AND c.relkind IN ('r','v','p','m')
            ORDER BY c.relname
            """,
            {"schema": self.schema}, max_rows=self.CATALOG_ROWS,
        )

    def describe_table(self, table: str) -> dict[str, Any]:
        name = self._table_exists(table)
        cols = self.run(
            """
            SELECT a.attname AS column_name, format_type(a.atttypid, a.atttypmod) AS data_type,
                   NOT a.attnotnull AS nullable,
                   has_column_privilege(a.attrelid, a.attnum, 'SELECT') AS readable
            FROM pg_attribute a
            WHERE a.attrelid = (quote_ident(%(schema)s) || '.' || quote_ident(%(table)s))::regclass
              AND a.attnum > 0 AND NOT a.attisdropped
            ORDER BY a.attnum
            """,
            {"schema": self.schema, "table": name}, max_rows=1000,
        )
        cons = self.run(
            """
            SELECT con.conname AS name,
                   CASE con.contype WHEN 'p' THEN 'primary key' WHEN 'f' THEN 'foreign key'
                        WHEN 'u' THEN 'unique' END AS kind,
                   pg_get_constraintdef(con.oid) AS definition,
                   CASE WHEN con.conrelid = rel.oid THEN 'outgoing' ELSE 'incoming' END AS direction,
                   src.relname AS from_table
            FROM pg_constraint con
            JOIN (SELECT (quote_ident(%(schema)s) || '.' || quote_ident(%(table)s))::regclass::oid AS oid) rel
              ON con.conrelid = rel.oid OR con.confrelid = rel.oid
            JOIN pg_class src ON src.oid = con.conrelid
            WHERE con.contype IN ('p', 'f', 'u')
            ORDER BY 4 DESC, 2, 1
            """,
            {"schema": self.schema, "table": name}, max_rows=500,
        )
        return {
            "table": name,
            "schema": self.schema,
            "columns": cols.as_records(),
            "constraints": cons.as_records(),
        }

    def find_columns(self, keyword: str) -> QueryResult:
        kw = (keyword or "").strip()
        if not kw or len(kw) > 60:
            raise DatabaseError("keyword must be 1 to 60 characters")
        return self.run(
            """
            SELECT c.relname AS table_name, a.attname AS column_name,
                   format_type(a.atttypid, a.atttypmod) AS data_type,
                   has_column_privilege(c.oid, a.attnum, 'SELECT') AS readable
            FROM pg_attribute a
            JOIN pg_class c ON c.oid = a.attrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = %(schema)s AND c.relkind IN ('r','v','p','m')
              AND a.attnum > 0 AND NOT a.attisdropped
              AND (a.attname ILIKE %(pattern)s OR c.relname ILIKE %(pattern)s)
            ORDER BY c.relname, a.attnum
            """,
            {"schema": self.schema, "pattern": f"%{kw}%"}, max_rows=500,
        )

    def sample_rows(self, table: str, limit: int) -> QueryResult:
        name = self._table_exists(table)
        desc = self.describe_table(name)
        readable = [c["column_name"] for c in desc["columns"] if c["readable"]]
        locked = [c["column_name"] for c in desc["columns"] if not c["readable"]]
        if not readable:
            raise DatabaseError(f"no readable columns in {name!r}")
        query = sql.SQL("SELECT {cols} FROM {schema}.{table}").format(
            cols=sql.SQL(", ").join(sql.Identifier(c) for c in readable),
            schema=sql.Identifier(self.schema), table=sql.Identifier(name),
        )
        res = self.run(query, max_rows=min(limit, 50), table=name)
        if locked:
            res.notes.append("Locked for secrets, not shown: " + ", ".join(locked))
        return res

    def known_sql(self, name: str) -> str:
        try:
            return QUERIES[name]
        except KeyError:
            raise DatabaseError(f"unknown query {name!r}") from None

    def known(self, name: str, params: dict[str, Any] | None = None,
              max_rows: int | None = None) -> QueryResult:
        try:
            query = QUERIES[name]
        except KeyError:
            raise DatabaseError(f"unknown query {name!r}") from None
        return self.run(query, params or {}, max_rows=max_rows)


def connect_hint(detail: str, cfg: DbConfig) -> str:
    """A failed PostgreSQL connection in plain words: what to check first, the
    server's own reason in brackets (without psycopg's connection prefix)."""
    reason = detail.split("FATAL:", 1)[-1].strip() if "FATAL:" in detail else detail
    low = detail.lower()
    where = f"{cfg.host}:{cfg.port}"
    if "password authentication failed" in low:
        hint = f"the database refused the login of {cfg.user!r}: check IGEL_MCP_DB_USER and IGEL_MCP_DB_PASSWORD"
    elif "no pg_hba.conf entry" in low:
        hint = (f"PostgreSQL does not let {cfg.user!r} connect from this machine to database {cfg.name!r}: "
                "check IGEL_MCP_DB_NAME, and pg_hba.conf on the database server")
    elif "does not exist" in low and "database" in low:
        hint = f"database {cfg.name!r} does not exist: check IGEL_MCP_DB_NAME"
    elif "timeout" in low:
        hint = f"no answer from {where}: check IGEL_MCP_DB_HOST, IGEL_MCP_DB_PORT and firewalls"
    elif "resolve host" in low or "name or service not known" in low:
        hint = f"cannot resolve {cfg.host!r}: check IGEL_MCP_DB_HOST"
    elif "refused" in low or "closed the connection" in low:
        hint = f"no PostgreSQL at {where}: check IGEL_MCP_DB_HOST and IGEL_MCP_DB_PORT"
    else:
        return f"cannot connect to the UMS database at {where}: {reason}"
    return f"cannot connect to the UMS database: {hint} ({reason})"


def _first_line(exc: BaseException) -> str:
    text = str(exc).strip()
    return text.splitlines()[0] if text else type(exc).__name__
