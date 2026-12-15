"""Interface every database backend implements.

The tools only talk to this interface. A new database type (embedded Derby,
SQL Server, Oracle) is a new backend plus its own versions of the known
queries, the guard, masking and tools stay the same.
"""

from __future__ import annotations

import datetime as dt
import decimal
import re
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from igel_mcp.config import DbConfig
from igel_mcp.masking import mask_rows

IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,62}$")
# a string literal (left alone) or a :name placeholder
_PARAM = re.compile(r"'(?:[^']|'')*'|(?<![:\w]):([a-z_][a-z0-9_]*)")


class DatabaseError(RuntimeError):
    """A database call failed. The message is safe to show to the user."""


@dataclass
class QueryResult:
    columns: list[str]
    rows: list[list[Any]]
    truncated: bool = False
    masked: int = 0
    notes: list[str] = field(default_factory=list)

    def as_records(self) -> list[dict[str, Any]]:
        return [dict(zip(self.columns, (to_json(v) for v in row))) for row in self.rows]

    def summary(self) -> dict[str, Any]:
        out: dict[str, Any] = {"row_count": len(self.rows), "truncated": self.truncated}
        if self.masked:
            out["masked_values"] = self.masked
        if self.notes:
            out["notes"] = list(self.notes)
        return out


def to_json(value: Any) -> Any:
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return f"<binary, {len(bytes(value))} bytes>"
    return value


def check_identifier(name: str, what: str = "name") -> str:
    if not IDENTIFIER.match(name or ""):
        raise DatabaseError(f"invalid {what}: {name!r}")
    return name.lower()


def bind(query: str, params: dict[str, Any]) -> tuple[str, list[Any]]:
    """Turn :name placeholders into ? markers (JDBC, ODBC). A list value expands to
    a comma-separated list for IN (...). An empty list becomes one marker bound
    to NULL, so the database takes its type from the column and nothing matches."""
    args: list[Any] = []

    def repl(m: re.Match[str]) -> str:
        key = m.group(1)
        if key is None:
            return m.group(0)
        if key not in params:
            raise DatabaseError(f"missing query parameter {key!r}")
        value = params[key]
        if isinstance(value, (list, tuple, set)):
            values = list(value)
            if not values:
                values = [None]
            args.extend(values)
            return ", ".join("?" * len(values))
        args.append(value)
        return "?"

    return _PARAM.sub(repl, query), args


class Backend(ABC):
    """One connected UMS database."""

    #: sqlglot dialect name, used by the guard
    dialect: str = ""
    #: shown to the model, so it writes the right SQL
    display_name: str = ""
    product_name: str = ""  # short name for people (--check), display_name may carry hints for the model
    #: True when the database itself locks secret columns for the read-only role
    column_lock: bool = True

    def __init__(self, cfg: DbConfig) -> None:
        self.cfg = cfg

    def cap(self, max_rows: int | None) -> int:
        if max_rows is None or max_rows <= 0:
            return self.cfg.max_rows
        return min(max_rows, self.cfg.max_rows)

    #: catalog queries (table lists) are not limited by the user row cap
    CATALOG_ROWS = 100000

    def run(self, sql: str, params: dict[str, Any] | None = None, *,
            max_rows: int | None = None, table: str | None = None,
            tables: list[str] | None = None) -> QueryResult:
        """Run one read-only statement and mask the result. tables: every table a
        free query reads, so secret columns are masked by table and name."""
        limit = max_rows if max_rows == self.CATALOG_ROWS else self.cap(max_rows)
        columns, rows, truncated = self._execute(sql, params or {}, limit)
        masked_rows, masked = mask_rows(columns, rows, table=table, tables=tables)
        return QueryResult(columns, masked_rows, truncated, masked)

    @abstractmethod
    def _execute(self, sql: str, params: dict[str, Any], max_rows: int
                 ) -> tuple[list[str], list[list[Any]], bool]:
        """Execute in a read-only transaction, return columns, rows, truncated."""

    def known_sql(self, name: str) -> str:
        """The SQL text of a built-in query that is plain SQL."""
        raise DatabaseError(f"query {name!r} has no SQL text on this database")

    def known_raw(self, name: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Rows of a built-in query as the driver returns them, without masking.
        Only for built-in queries with a binary column igel-mcp reads itself
        (configuration pages), never for SQL from a user or a model."""
        columns, rows, _ = self._execute(self.known_sql(name), params or {}, self.CATALOG_ROWS)
        return [dict(zip(columns, row)) for row in rows]

    @abstractmethod
    def list_tables(self) -> QueryResult: ...

    @abstractmethod
    def describe_table(self, table: str) -> dict[str, Any]: ...

    @abstractmethod
    def find_columns(self, keyword: str) -> QueryResult: ...

    @abstractmethod
    def sample_rows(self, table: str, limit: int) -> QueryResult: ...

    @abstractmethod
    def known(self, name: str, params: dict[str, Any] | None = None,
              max_rows: int | None = None) -> QueryResult:
        """Run one of the built-in queries by name."""
