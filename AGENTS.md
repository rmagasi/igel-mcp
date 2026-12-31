# AGENTS.md

Instructions for AI coding agents working in this repository. The rules for
people are in [CONTRIBUTING.md](CONTRIBUTING.md), they apply to agents too.

## What this is

Read-only MCP server for IGEL UMS and IGEL OS endpoints. Python 3.10 and newer,
FastMCP, the package is `src/igel_mcp`, dependencies are managed with uv and
fixed by `uv.lock`.

## Commands

```bash
# unit tests, no UMS needed, CI runs them on Linux and Windows
uv run --locked --extra dev --extra mssql --extra windows pytest -q -p no:cacheprovider tests/unit

# no names or addresses from a real environment in the tree
uv run --locked --extra dev python tools/check_tree.py

# the package builds, installs and starts
uv run --no-project --python 3.12 tools/check_package.py

# docs pages: links, anchors and pictures resolve
uv run --no-project website/build_docs.py --check
```

All four must pass before a change is done. `tests/lab` needs a real UMS
database (`IGEL_MCP_DB_*` or `IGEL_MCP_LAB_ENV`) and is skipped without one.
`tests/package` tests the built Windows exe and runs in the Windows package
workflow.

## Hard rules

- **Read-only by design.** No tool, query or HTTP call that writes to a UMS or
  a device. The IMI client does GET plus login and logout only. See
  [docs/safety.md](docs/safety.md)
- **Never request the IMI `shadow` facet**, it returns VNC credentials. `online`
  only per device, it opens a live connection to the endpoint
- **A database query has to work on all three databases** (PostgreSQL, SQL
  Server, the embedded database) and belongs in both query catalogs under the
  same name. A new table or column goes into the schema inventory, and into
  `SECRET_COLUMNS` in `src/igel_mcp/masking.py` if it holds a secret
- **No names, addresses or data from a real environment** in code, tests, docs
  or pictures. Fixtures are sanitised before they are added
- **No secrets in the repository.** Credentials come from environment variables
  or the credential store
- **A new dependency needs a reason**, every package ends up in the Windows
  installer and in the third-party notices
- **Versions and releases are the maintainer's.** Do not edit version numbers
  by hand (`tools/release.py` sets them in all files) and do not create or push
  tags: a `v*` tag signs a release and publishes to PyPI, which cannot be undone
- **Changelog.** A change users will notice goes under `## [Unreleased]` in
  `CHANGELOG.md` in the same change
- **IGEL behaviour changes per release.** Check kb.igel.com and name the UMS and
  IGEL OS version, see [docs/tested-with.md](docs/tested-with.md)

## Where things are

- `src/igel_mcp/server.py` holds the tools. `guard.py`, `allowlist.py` and
  `masking.py` are the safety layer, change them only with tests
- `docs/*.md` is the source of both the docs pages on the website and the docs
  in the package, `website/build_docs.py` builds the pages
- `website/` follows a design shared with other sites, do not restyle it
- `skills/igel-ums/` is the skill that ships in the package
