# Configuration

Settings come from environment variables or from an env file (`--env-file` or `IGEL_MCP_ENV_FILE`) with `KEY=value` lines.

**Passwords and tokens on Windows** belong in the secret store, not in the env file: the Windows Credential Manager of your account, or for the Windows service an encrypted file only the service and administrators can read. igel-mcp looks there for every secret setting the environment and the env file do not set.

```powershell
igel-mcp secret set IGEL_MCP_DB_PASSWORD                              # asks without echo
igel-mcp --env-file "$HOME\igel-mcp.env" secret import               # moves passwords out of an older env file
igel-mcp secret list                                                  # names only, never values
igel-mcp secret set IGEL_MCP_DB_PASSWORD --machine                    # for the Windows service (as administrator)
```

`--check` warns when a password still sits in plain text in the env file. On Linux and macOS there is no store yet: keep the env file readable only for the account that runs igel-mcp (`chmod 600`).

| Variable | Default | Meaning |
|---|---|---|
| `IGEL_MCP_DB_HOST` | | Database server, required for PostgreSQL and SQL Server (`host\instance` for a named instance). Derby: `localhost` |
| `IGEL_MCP_DB_PORT` | `5432` | SQL Server: `1433`, Derby: `1528` |
| `IGEL_MCP_DB_NAME` | | Database name, required for PostgreSQL and SQL Server. Derby: `rmdb` |
| `IGEL_MCP_DB_USER` | | The read-only role, required (not with Windows authentication) |
| `IGEL_MCP_DB_PASSWORD` | | Required (not with Windows authentication), never commit it |
| `IGEL_MCP_SECRET_STORE` | `user` on Windows, else `none` | Where secrets are looked up: `user` (Credential Manager), `machine` (encrypted file of the Windows service, its default), `none` |
| `IGEL_MCP_ENV_FILE` | | Optional path to a file with `KEY=value` lines, read as plain text. Keeps the password out of the MCP client config, variables set directly win |
| `IGEL_MCP_DB_SCHEMA` | `rmlogin` | UMS schema |
| `IGEL_MCP_DB_TYPE` | `postgres` | `postgres`, `mssql` or `derby` (embedded database) |
| `IGEL_MCP_DB_SSLMODE` | `prefer` | PostgreSQL sslmode |
| `IGEL_MCP_DB_AUTH` | `sql` | SQL Server: `sql` (login and password) or `windows` (the account igel-mcp runs under) |
| `IGEL_MCP_DB_ENCRYPT` | `yes` | SQL Server: `yes`, `no` or `strict` (TDS 8.0) |
| `IGEL_MCP_DB_TRUST_SERVER_CERT` | `false` | SQL Server: accept the server certificate without checking it, lab only |
| `IGEL_MCP_ODBC_DRIVER` | `ODBC Driver 18 for SQL Server` | SQL Server: ODBC driver name |
| `IGEL_MCP_MAX_ROWS` | `200` | Row cap per query (1 to 5000) |
| `IGEL_MCP_ENABLE_TOOLS` | | Tools to switch on that are off by default, comma separated: `ums_login_history`, `imi_login_history` (personal data) |
| `IGEL_MCP_DISABLE_TOOLS` | | Tools to switch off, comma separated |
| `IGEL_MCP_SCHEMA_CHECK` | `warn` | What the database tools do on a UMS schema version igel-mcp was not tested with: `warn` adds a note to every answer, `strict` refuses, `off` skips the check and also lets tables and columns through that igel-mcp does not know. Tested: schema 12.15 (UMS 12.15.100) |
| `IGEL_MCP_STATEMENT_TIMEOUT_MS` | `15000` | Statement timeout |
| `IGEL_MCP_JAVA_HOME` | | Derby only. Default: the Java of the UMS (`_jvm`), then `JAVA_HOME` |
| `IGEL_MCP_IMI_URL` | | UMS address with port 8443, https only |
| `IGEL_MCP_IMI_USER` | | UMS administrator for igel-mcp. Optional on a server whose IMI clients all send their own account |
| `IGEL_MCP_IMI_PASSWORD` | | Never commit it |
| `IGEL_MCP_IMI_CA_FILE` | | CA certificate (PEM) when the UMS certificate is not publicly trusted |
| `IGEL_MCP_IMI_TIMEOUT_S` | `30` | Timeout per IMI request |
| `IGEL_MCP_DERBY_CLASSPATH` | | Derby only. Default: `derbyclient` and `derbyshared` from the UMS (`rmguiserver\lib`) |
| `IGEL_MCP_HTTP_HOST` | `127.0.0.1` | Server mode: address to listen on |
| `IGEL_MCP_HTTP_PORT` | `8765` | Server mode: port |
| `IGEL_MCP_HTTP_CERT`, `IGEL_MCP_HTTP_KEY` | | Server mode: TLS certificate chain and key (PEM), required off loopback |
| `IGEL_MCP_HTTP_NAMES` | the listen address | Server mode: allowed Host names, comma separated |
| `IGEL_MCP_HTTP_TOKENS` | | Server mode: `name:hash` entries from `igel-mcp token new`, comma separated, required. An entry can end with `:until=YYYY-MM-DD` (`igel-mcp token new <client> --days N`), the token is refused from the day after |
| `IGEL_MCP_HTTP_LOG` | stderr | Server mode: log file |
| `IGEL_MCP_CONNECT_URL` | | Connect: server URL, if not given on the command line |
| `IGEL_MCP_CONNECT_TOKEN` | | Connect: the client token, never commit it |
| `IGEL_MCP_CONNECT_CA_FILE` | | Connect: CA certificate (PEM) for a private CA |
| `IGEL_MCP_CONNECT_UMS_USER`, `IGEL_MCP_CONNECT_UMS_PASSWORD` | | Connect: the person's own UMS account, required for a permission-bound client token, never commit it |
| `IGEL_MCP_MODE` | `full` | `full` (database and IMI) or `imi` (permission-bound: IMI tools only) |

Back to the [README](../README.md).
