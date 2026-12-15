"""Read-only check for free SQL queries.

Second layer of the read-only guarantee. The first layer is the database:
a role with SELECT only, read-only sessions and column-level locks on secrets.
This check makes sure exactly one SELECT reaches the database, in the dialect
of the connected backend.
"""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

import logging
import re

# sqlglot logs a warning for every statement it cannot parse fully. Those
# statements are rejected anyway, keep stderr quiet for the MCP client.
logging.getLogger("sqlglot").setLevel(logging.ERROR)


class QueryRejected(ValueError):
    """The query is not a single read-only SELECT."""


def _node_types(*names: str) -> tuple[type, ...]:
    return tuple(t for t in (getattr(exp, n, None) for n in names) if isinstance(t, type))


# Statements and clauses that write, lock, change session state or run commands.
_FORBIDDEN_NODES = _node_types(
    "Insert", "Update", "Delete", "Merge", "Create", "Drop", "Alter", "AlterTable",
    "TruncateTable", "Command", "Into", "Lock", "Set", "SetItem", "Transaction",
    "Commit", "Rollback", "Copy", "Grant", "Revoke", "Use", "Pragma", "LoadData",
    "Analyze", "Kill", "Refresh", "Cache", "Uncache", "Declare", "Execute",
)

# Root nodes that are read-only queries.
_ALLOWED_ROOTS = _node_types("Select", "Union", "Intersect", "Except", "SetOperation", "Subquery")

# Functions with side effects or server file access, per dialect. Matched on the
# lower-case name, a trailing "*" means prefix.
_FORBIDDEN_FUNCTIONS: dict[str, tuple[str, ...]] = {
    "postgres": (
        "pg_sleep*", "pg_read*", "pg_ls_*", "pg_stat_file", "pg_file*", "pg_logdir*",
        "lo_*", "dblink*", "set_config", "pg_terminate_backend", "pg_cancel_backend",
        "pg_reload_conf", "pg_rotate_logfile", "pg_advisory*", "pg_try_advisory*",
        "pg_switch_wal", "pg_create*", "pg_drop*", "pg_replication*", "pg_promote",
        "nextval", "setval", "query_to_xml*", "cursor_to_xml*", "pg_notify",
        "txid_current", "pg_current_xact_id", "pg_export_snapshot",
    ),
    "tsql": (
        "xp_*", "sp_*", "openrowset", "opendatasource", "openquery", "openxml",
        "fn_get_audit_file", "fn_trace_gettable", "fn_xe_file_target_read_file",
        "fn_dblog", "fn_dump_dblog", "pwdcompare", "pwdencrypt",
    ),
    "derby": ("syscs_*",),
}

# T-SQL statements that sqlglot may not parse into nodes. Blocked by text.
_TSQL_TEXT = re.compile(r"\b(waitfor|shutdown|reconfigure|dbcc|bulk\s+insert)\b", re.IGNORECASE)

# sqlglot has no Derby dialect, its default dialect parses Derby SELECTs.
_SQLGLOT_DIALECT = {"derby": None}

# Derby keeps users and password hashes in database properties, reachable
# through SYSCS_UTIL functions and SYSCS_DIAG tables. Blocked by text, which
# also covers quoted and schema-qualified forms.
_FORBIDDEN_TEXT = {
    "derby": re.compile(r"syscs_|sysusers|\bsysibm\.sysauth", re.IGNORECASE),
    "tsql": _TSQL_TEXT,
}


def _function_name(node: exp.Expression) -> str:
    if isinstance(node, exp.Anonymous):
        this = node.this
        name = this.name if isinstance(this, exp.Expression) else str(this)
        return name.strip('"[]`').lower()
    name = getattr(node, "sql_name", None)
    try:
        return (name() if callable(name) else type(node).__name__).lower()
    except Exception:  # pragma: no cover - defensive
        return type(node).__name__.lower()


def _is_forbidden_function(name: str, patterns: tuple[str, ...]) -> bool:
    for pattern in patterns:
        if pattern.endswith("*"):
            if name.startswith(pattern[:-1]):
                return True
        elif name == pattern:
            return True
    return False


def check_select(sql: str, dialect: str, secret_columns: bool = False) -> exp.Expression:
    """Return the parsed query if it is exactly one read-only SELECT, else raise.

    secret_columns=True also rejects every reference to a secret column (by name,
    whatever alias or function wraps it). Used where the database has no
    column-level lock, such as the embedded Derby database. Two more ways to
    read a column without naming it are closed there, for queries that read a
    table with secret columns: SELECT * (also t.*), and a column list on a table
    alias (AS x(c1, c2)), which renames the columns before any check sees them.
    """
    if not sql or not sql.strip():
        raise QueryRejected("empty query")
    text_rule = _FORBIDDEN_TEXT.get(dialect)
    if text_rule and text_rule.search(sql):
        raise QueryRejected("system procedures, server commands and user tables are not allowed")
    read = _SQLGLOT_DIALECT.get(dialect, dialect)
    try:
        statements = [s for s in sqlglot.parse(sql, read=read) if s is not None]
    except ParseError as exc:
        raise QueryRejected(f"could not parse the query as {dialect} SQL: {exc}") from exc
    if len(statements) != 1:
        raise QueryRejected(f"exactly one statement allowed, got {len(statements)}")
    tree = statements[0]
    if not isinstance(tree, _ALLOWED_ROOTS):
        raise QueryRejected(f"only SELECT is allowed, got {type(tree).__name__}")
    patterns = _FORBIDDEN_FUNCTIONS.get(dialect, ())
    tables = [t.name.lower() for t in tree.find_all(exp.Table)] if secret_columns else []
    guarded: list[str] = []
    if secret_columns:
        from igel_mcp.masking import tables_with_secrets

        guarded = tables_with_secrets(tables)
    for node in tree.walk():
        if isinstance(node, _FORBIDDEN_NODES):
            raise QueryRejected(f"not allowed in a read-only query: {type(node).__name__}")
        if isinstance(node, exp.Func):
            name = _function_name(node)
            if _is_forbidden_function(name, patterns):
                raise QueryRejected(f"function not allowed: {name}")
        if guarded and isinstance(node, exp.Star) and not isinstance(node.parent, exp.Count):
            raise QueryRejected(
                f"SELECT * is not allowed on {', '.join(guarded)}: the table holds secret columns "
                "and this database has no column lock. Name the columns you need, "
                "db_describe_table lists them (readable: false marks the secret ones)")
        if guarded and isinstance(node, exp.TableAlias) and node.args.get("columns"):
            raise QueryRejected(
                f"a column list on a table alias is not allowed in a query on {', '.join(guarded)}: "
                "it would rename secret columns. Use the real column names")
        if secret_columns and isinstance(node, exp.Column):
            from igel_mcp.masking import is_secret_column

            col = node.name.lower()
            if is_secret_column(col, tables):
                raise QueryRejected(f"column {col!r} holds secrets and cannot be queried here")
    return tree
