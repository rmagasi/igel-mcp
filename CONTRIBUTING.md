# Contributing

igel-mcp is maintained by one person in his own time. Reports and fixes are welcome, answers can take a few days.

## Reporting a problem

- A bug or a question: open an [issue](https://github.com/rmagasi/igel-mcp/issues). Give the igel-mcp version (`igel-mcp --version`), the UMS and IGEL OS version, the setup (database type, IMI, server mode or local), the AI app, and what `igel-mcp --check` prints.
- A security problem: not as an issue, see [SECURITY.md](SECURITY.md).
- Never paste passwords or data from a production UMS. Replace real server and device names if you want to keep them private.

## Changes

- Changes come as pull requests against `main`. Every pull request is reviewed by the maintainer before it is merged, nobody else can merge.
- igel-mcp is read-only by design. A change that lets it write to a UMS or a device will not be merged.
- A database query has to work on all three databases (PostgreSQL, SQL Server, the embedded database) and belongs in both query catalogs under the same name. A new table or column has to be in the schema inventory and, if it holds a secret, in the list of secret columns.
- No names, addresses or data from a real environment in code, tests, docs or pictures. `python tools/check_tree.py` must stay clean.
- Add or adjust tests for what you change. `uv run --extra dev pytest tests/unit` needs no UMS and must pass, CI runs it on Linux and Windows.
- New dependencies need a reason: every package ends up in the Windows installer and in `THIRD-PARTY-NOTICES.txt`.

By contributing you agree that your contribution is licensed under the Apache License 2.0, like the rest of the project.

## Releases

Releases are built by GitHub Actions from a version tag, from the versions in `uv.lock`. Files built anywhere else are not published. See the [code signing policy](docs/code-signing-policy.md).
