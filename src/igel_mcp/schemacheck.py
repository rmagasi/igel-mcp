"""Is this UMS database a version igel-mcp was tested with?

The list of secret columns (masking.py), the column lock scripts and the
built-in queries come from one UMS schema version. A UMS update can add
tables and columns, among them new secrets igel-mcp does not know. The
database tools therefore say so on an untested version, or refuse.

IGEL_MCP_SCHEMA_CHECK: warn (default), strict (database tools refuse on an
untested version) or off.
"""

from __future__ import annotations

import os

#: schema versions (schemaversion.majorversion.minorversion) the secret column
#: list and the queries were checked against. UMS 12.15.100 has schema 12.15.
TESTED_SCHEMA_VERSIONS = ("12.15",)

MODES = ("warn", "strict", "off")


def mode() -> str:
    value = os.environ.get("IGEL_MCP_SCHEMA_CHECK", "warn").strip().lower() or "warn"
    return value if value in MODES else "warn"


def is_tested(version: str | None) -> bool:
    return bool(version) and str(version).strip() in TESTED_SCHEMA_VERSIONS


def warning(version: str | None, app_version: str) -> str | None:
    """The note for an untested schema version, None when all is fine."""
    if is_tested(version):
        return None
    tested = ", ".join(TESTED_SCHEMA_VERSIONS)
    found = (f"This UMS database has schema version {version}"
             if version else "The schema version of this UMS database could not be read")
    return (f"{found}, igel-mcp {app_version} was tested with {tested}. Its list of secret columns "
            "and its column lock come from the tested version, so a newer UMS can hold secrets "
            "that are not hidden yet. Do not pass on values from columns that look like keys, "
            "tokens or passwords, and update igel-mcp (after a UMS update also renew the column "
            "lock). IGEL_MCP_SCHEMA_CHECK=strict refuses instead of warning.")


def refusal(version: str | None, app_version: str) -> str:
    tested = ", ".join(TESTED_SCHEMA_VERSIONS)
    found = f"schema version {version}" if version else "a schema version that could not be read"
    return (f"the database tools are switched off: this UMS database has {found}, igel-mcp "
            f"{app_version} was tested with {tested} and IGEL_MCP_SCHEMA_CHECK=strict is set. "
            "Update igel-mcp, or set IGEL_MCP_SCHEMA_CHECK=warn to work with a warning. "
            "The imi_* tools are not affected")
