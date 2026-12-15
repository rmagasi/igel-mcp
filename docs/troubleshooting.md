# Troubleshooting

`igel-mcp --check` tests the configured database and IMI and prints what went wrong. The messages name the setting to check, the most common ones:

| Message starts with | What to do |
|---|---|
| `the database refused the login` / `SQL Server refused the login` | User or password wrong. On SQL Server also check that the login may open the database (`IGEL_MCP_DB_NAME`) |
| `PostgreSQL does not let ... connect from this machine` | Add a `pg_hba.conf` line for `mcp_reader` from this machine on the database server |
| `no answer from host:port` | Host or port wrong, or a firewall in between. SQL Server must accept TCP connections |
| `the ODBC driver ... is not installed` | `igel-mcp odbc install`, or Install driver in the setup wizard, or install the Microsoft ODBC Driver 18 for SQL Server yourself |
| `the SQL Server certificate is not trusted` / `the UMS web certificate is not trusted` | Give the server a certificate from a CA this machine trusts. For the IMI point `IGEL_MCP_IMI_CA_FILE` to the CA |
| `IMI login refused` | `IGEL_MCP_IMI_USER` or `IGEL_MCP_IMI_PASSWORD` wrong |
| `no answer from <host>:<port>` (IMI) | Host or port in `IGEL_MCP_IMI_URL` wrong (the UMS web port, usually 8443), or a firewall in between |
| `accepted the connection but did not answer` | The UMS server is busy or still starting (up to a few minutes after a restart). Try again, or raise `IGEL_MCP_IMI_TIMEOUT_S` |
| `IMI refused (403): the UMS license` | The IMI needs a UMS license at Standard or higher |
| `igel-mcp server ... not reachable` | The server's firewall rule allows only the listed admin PCs. Run the wizard on the server as administrator and add this PC's address, then check that the `igel-mcp` service is running |
| `the igel-mcp server refused the request` | The client token is wrong or was removed on the server. Get a new client file from the server's wizard and import it again |
| `wrong passphrase, or the client file was changed` | The passphrase does not match the client file, or address, name or mode in the file were edited. Dashes, blanks and upper or lower case do not matter. If the passphrase is lost, remove the client in the server's wizard and add it again |
| `permission denied ... secret columns are locked` | Intended, keys and passwords cannot be read |
| `Only the first 200 rows are shown` | Filter the question, or ask for a total |
| The AI app shows no igel tools | Run the command from its entry with `--check` in PowerShell, then restart the app completely (Claude Desktop: tray icon > Quit). ChatGPT stuck on its loading screen: a broken `config.toml`, see [Connect AI apps](ai-apps.md) |

Back to the [README](../README.md).
