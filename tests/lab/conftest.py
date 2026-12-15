"""Lab tests run against a real UMS database as the read-only role.

Set IGEL_MCP_DB_* in the environment, or IGEL_MCP_LAB_ENV to a KEY=value file.
The file is read here as plain text, nothing in it is interpreted by a shell.
"""

import os
from pathlib import Path

import pytest

from igel_mcp.config import load_db_config
from igel_mcp.db import create_backend


def _load_env_file() -> None:
    path = os.environ.get("IGEL_MCP_LAB_ENV")
    if not path or not Path(path).is_file():
        return
    for line in Path(path).read_text("utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value)


_load_env_file()


@pytest.fixture(scope="session")
def backend():
    cfg = load_db_config()
    if cfg is None:
        pytest.skip("no lab database configured")
    return create_backend(cfg)
