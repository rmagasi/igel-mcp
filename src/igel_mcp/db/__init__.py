"""Database access, one backend per database type."""

from __future__ import annotations

from igel_mcp.config import DbConfig
from igel_mcp.db.base import Backend, DatabaseError, QueryResult


def create_backend(cfg: DbConfig) -> Backend:
    if cfg.db_type == "postgres":
        from igel_mcp.db.postgres import PostgresBackend

        return PostgresBackend(cfg)
    if cfg.db_type == "derby":
        from igel_mcp.db.derby import DerbyBackend

        return DerbyBackend(cfg)
    if cfg.db_type == "mssql":
        from igel_mcp.db.mssql import MssqlBackend

        return MssqlBackend(cfg)
    raise DatabaseError(f"database type {cfg.db_type!r} is not supported yet")


__all__ = ["Backend", "DatabaseError", "QueryResult", "create_backend"]
