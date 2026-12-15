"""Only what igel-mcp knows may be read: tables and columns of the tested schema.

The secret column list is a denylist built from one UMS schema version. A UMS
update can add a table or a column that holds a secret, and a denylist cannot
know it. This module turns it around for free queries: a table or column that
is not in schema_inventory.py is refused, or hidden when a SELECT * returns it.
Known data keeps working on a newer UMS, only what is new stays hidden until
igel-mcp was updated.

Applies to db_query, db_sample_rows and db_describe_table on every database
type. The built-in ums_* queries read known tables only. Switched off together
with the schema check (IGEL_MCP_SCHEMA_CHECK=off).
"""

from __future__ import annotations

from typing import Any

from sqlglot import exp

from igel_mcp import schemacheck
from igel_mcp.guard import QueryRejected
from igel_mcp.masking import MASK
from igel_mcp.schema_inventory import TABLES, VERSION

HIDDEN = "***hidden: not in the known schema***"

#: known tables that are missing from the PostgreSQL inventory: rmsequences is
#: an empty legacy table of the embedded database and of SQL Server (columns
#: read from the embedded database of UMS 12.15.100)
EXTRA_TABLES: dict[str, tuple[str, ...]] = {
    "rmsequences": ("seqname", "currval", "step"),
}


def enabled() -> bool:
    return schemacheck.mode() != "off"


def is_known_table(table: str) -> bool:
    return table.lower() in TABLES or table.lower() in EXTRA_TABLES


def known_columns(tables: Any) -> set[str]:
    out: set[str] = set()
    for t in tables:
        name = str(t).lower()
        out.update(TABLES.get(name, EXTRA_TABLES.get(name, ())))
    return out


def _unknown_table(name: str) -> QueryRejected:
    return QueryRejected(
        f"table {name!r} is not part of the UMS schema igel-mcp knows ({VERSION}). It may be new "
        "in this UMS version and is not readable until igel-mcp was updated. db_list_tables "
        "shows the known tables")


def _tables(tree: exp.Expression, ums_schema: str) -> tuple[list[str], list[str]]:
    """UMS tables and system catalog tables a query reads, lower case."""
    ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    ums: list[str] = []
    system: list[str] = []
    for t in tree.find_all(exp.Table):
        if not isinstance(t.this, exp.Identifier):
            continue                                  # a table function, the guard judges it
        name = t.name.lower()
        schema = (t.db or "").lower()
        if not schema and name in ctes:
            continue
        if (schema and schema != ums_schema.lower()) or (not schema and name.startswith("pg_")):
            system.append(f"{schema}.{name}" if schema else name)
        else:
            ums.append(name)
    return ums, system


def _aliases(tree: exp.Expression) -> set[str]:
    names = {a.alias.lower() for a in tree.find_all(exp.Alias) if a.alias}
    for ta in tree.find_all(exp.TableAlias):
        names.update(c.name.lower() for c in ta.columns)
    return names


def _plain_star(node: exp.Star) -> bool:
    """True for SELECT * and SELECT t.*, and for COUNT(*)."""
    parent = node.parent
    if isinstance(parent, exp.Count):
        return True
    if isinstance(parent, exp.Column):
        parent = parent.parent
    return isinstance(parent, exp.Select)


def check(tree: exp.Expression, ums_schema: str = "rmlogin") -> set[str] | None:
    """Refuse what is not in the known schema. For a query with SELECT * it
    returns the column names the result may show (for hide_unknown), else None:
    without a star every column was named and checked here."""
    ums, system = _tables(tree, ums_schema)
    for name in ums:
        if not is_known_table(name):
            raise _unknown_table(name)
    if system and ums:
        raise QueryRejected(
            f"one query cannot read UMS tables and system catalogs ({', '.join(sorted(set(system)))}) "
            "together. Use db_list_tables, db_describe_table and db_find_columns for the structure")
    if system or not ums:
        return None
    stars = [n for n in tree.find_all(exp.Star)]
    for star in stars:
        if not _plain_star(star):
            raise QueryRejected("a star inside a function or expression is not allowed (for example "
                                "row_to_json(t.*)): use SELECT * or name the columns")
    has_star = any(not isinstance(s.parent, exp.Count) for s in stars)
    if has_star and tree.find(exp.Union, exp.Intersect, exp.Except):
        raise QueryRejected("SELECT * is not allowed in a UNION, INTERSECT or EXCEPT: name the columns")
    for ta in tree.find_all(exp.TableAlias):
        if ta.columns:
            raise QueryRejected("a column list on a table alias (AS x(c1, c2)) is not allowed on UMS "
                                "tables, it renames columns: use the real column names")
    allowed = known_columns(ums) | _aliases(tree)
    for col in tree.find_all(exp.Column):
        if isinstance(col.this, exp.Star):
            continue
        name = col.name.lower()
        if name and name not in allowed:
            raise QueryRejected(
                f"column {name!r} is not known in {', '.join(sorted(set(ums)))} (UMS schema {VERSION}). "
                "It may be new in this UMS version and is not readable until igel-mcp was updated. "
                "db_describe_table shows the known columns")
    return allowed if has_star else None


def hide_unknown(columns: list[str], rows: list[list[Any]], allowed: set[str]) -> list[str]:
    """Blank the values of result columns that are not known, in place. Returns
    the names of the hidden columns."""
    idx = [i for i, c in enumerate(columns) if c.lower() not in allowed]
    for row in rows:
        for i in idx:
            if row[i] is not None and row[i] != MASK:
                row[i] = HIDDEN
    return [columns[i] for i in idx]


def hidden_note(names: list[str]) -> str:
    return (f"{len(names)} column(s) are not in the UMS schema igel-mcp knows ({VERSION}) and are "
            f"hidden: {', '.join(names)}. They may be new in this UMS version")
