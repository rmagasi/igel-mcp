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

## Claude Desktop's workspace no longer starts after igel-mcp 0.1.0

Only version 0.1.0, fixed in 0.1.1.

**What happened.** When the setup wizard (or `igel-mcp client import`) of 0.1.0 added igel-mcp to Claude Desktop, it also created the folder `%LOCALAPPDATA%\Packages\Claude_<id>\LocalCache\Roaming\Claude` if it was missing. On a PC where Claude Desktop keeps its data in `%APPDATA%\Claude`, Claude Desktop then treats the new folder as its data folder. Its Windows service looks there for the files of its workspace and does not find them.

**How to tell.** Normal chats and the igel tools work. Everything that needs Claude Desktop's workspace (Cowork tasks, running code) fails to start since you ran the 0.1.0 wizard. The log `%LOCALAPPDATA%\Claude\Logs\cowork_vm_node.log` says `VHDX file not found` with a path under `Packages\Claude_...\LocalCache\Roaming\Claude`.

**Repair.** This worked on the author's PC with Claude Desktop 19.28495.1, it is not an official fix by Anthropic. Close Claude Desktop completely (tray icon > Quit), then in PowerShell:

```powershell
$new = (Get-Item "$env:LOCALAPPDATA\Packages\Claude_*\LocalCache\Roaming\Claude").FullName
Move-Item "$env:APPDATA\Claude\vm_bundles" $new
Move-Item "$env:APPDATA\Claude\claude-code-vm" $new
```

Start Claude Desktop again. Nothing is deleted, to undo move the two folders back. A link (junction) instead of moving does not work, Claude Desktop refuses links there. If it still does not start, the log names the next file it misses, and a new issue with that line helps: https://github.com/rmagasi/igel-mcp/issues

## igel-mcp no longer starts after an update

Fixed in 0.1.2: setup takes care of a running igel-mcp, it asks or ends it itself. This section is for an update done with the setup of 0.1.0 or 0.1.1.

Signs: the setup took minutes and ended with "You must restart your computer before you can use the software". After the restart, "Configure igel-mcp" shows "Failed to start embedded python interpreter!".

Cause: `igel-mcp.exe` was running during the update, started by an AI app. Windows could not replace the files in use and put them off until the restart. Normally Windows asks to close the program first. It does not ask when the policy `DisableAutomaticApplicationShutdown` is set on the PC, because `igel-mcp.exe` has no window that the older dialog could list.

Fix:

1. Quit every AI app that uses igel-mcp. Claude Desktop: right-click the tray icon, Quit.
2. Run the setup of the same version again and choose Repair.
3. Check: `igel-mcp --version`

Your settings and the entries in the AI apps stay as they are.

Back to the [README](../README.md).
