"""The setup SQL scripts, shipped with the package.

`igel-mcp sql <type>` writes the script that creates the read-only database
user for one database type, so an install from the ZIP or with uv needs no
copy of the repository. Database and schema names can be filled in, the
password never: it stays a placeholder, so it does not end up in the shell
history or the process list.
"""

from __future__ import annotations

import re
from importlib import resources
from pathlib import Path

SCRIPTS = {
    "mssql": "mssql_mcp_reader.sql",
    "postgres": "mcp_reader_column_lock.sql",
    "derby": "derby_mcp_reader.sql",
}
PASSWORD_PLACEHOLDER = "<choose a password>"
_DENY_MARKER = "-- No SELECT on secret columns."


class ScriptError(ValueError):
    pass


def script_path(name: str) -> Path:
    """The script file: inside the installed package, or in the repository for
    an editable install."""
    try:
        packaged = Path(str(resources.files("igel_mcp").joinpath("sql_files", name)))
        if packaged.is_file():
            return packaged
    except (ModuleNotFoundError, NotADirectoryError):
        pass
    return Path(__file__).resolve().parents[2] / "sql" / name


def _check_name(kind: str, value: str) -> None:
    if not value or not all(c.isalnum() or c == "_" for c in value):
        raise ScriptError(f"{kind}: letters, digits and _ only, got {value!r}")


DEFAULT_LOGIN = "mcp_reader"


def render(db_type: str, database: str | None = None, schema: str | None = None,
           deny_only: bool = False, login: str | None = None) -> str:
    """The script for db_type with the given names filled in. login: another
    name than mcp_reader for the read-only login or role, one per installation
    of igel-mcp (SQL Server and PostgreSQL)."""
    if db_type not in SCRIPTS:
        raise ScriptError(f"unknown database type {db_type!r}, use one of {', '.join(SCRIPTS)}")
    for kind, value in (("--database", database), ("--schema", schema), ("--login", login)):
        if value is not None:
            _check_name(kind, value)
    if login and len(login) > 63:
        raise ScriptError("--login: at most 63 characters")
    if login and db_type == "derby":
        raise ScriptError("--login: not used for Derby, the embedded database has one igel-mcp on the UMS server")
    text = script_path(SCRIPTS[db_type]).read_text(encoding="utf-8")
    if login and login != DEFAULT_LOGIN:
        text = re.sub(r"\bmcp_reader\b", login, text)

    if db_type == "mssql":
        if deny_only:
            head, sep, tail = text.partition(_DENY_MARKER)
            if not sep:
                raise ScriptError("DENY part not found in the SQL Server script")
            text = ("-- igel-mcp: secret column locks for mcp_reader, run again after every UMS update.\n"
                    "-- The login and user exist already, this part only renews the DENY entries.\n\n"
                    "USE [<database>]\nGO\n" + sep + tail)
        if database:
            text = text.replace("<database>", database)
        if schema:
            text = text.replace("<schema>", schema)
    elif db_type == "postgres":
        if database:
            raise ScriptError("--database: not used for PostgreSQL, connect with psql -d <database>")
        if deny_only:
            raise ScriptError("--deny-only: the PostgreSQL script is only the column lock, run it whole")
        if schema and schema != "rmlogin":
            text = (text.replace("rmlogin.%I", f"{schema}.%I")
                    .replace("table_schema = 'rmlogin'", f"table_schema = '{schema}'"))
    else:
        if database or schema or deny_only:
            raise ScriptError("--database, --schema and --deny-only are not used for Derby")
    return text


def needs_password(text: str) -> bool:
    return PASSWORD_PLACEHOLDER in text
