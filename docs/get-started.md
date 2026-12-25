# Get started

## Which setup fits

Decide this first. igel-mcp runs in one of two places: on your admin PC next to the AI app, or on the UMS server in [server mode](server-mode.md). Where your UMS keeps its database decides which one you need:

| Your UMS | Where igel-mcp runs | Start with |
|---|---|---|
| Database on SQL Server or PostgreSQL, UMS on Windows or Linux | On your admin PC, next to your AI app | [Quick start](#quick-start) |
| Embedded database (no external database), UMS on Windows or Linux | On the UMS server, as a service. The AI app on your PC connects over HTTPS | Windows: [Server mode](server-mode.md) with the setup wizard. Linux: [Setup (embedded database)](setup-by-hand.md#setup-embedded-database), then [Server mode](server-mode.md) by hand |
| Any UMS with a Standard license or higher, no database access wanted | On your admin PC, IMI only | [Quick start](#quick-start), choose "No database, IMI only" |
| Users who are not full UMS administrators | IMI only, each with their own UMS account | Permission-bound mode, see [Safety](safety.md#safety) |

The database gives the most detail (effective settings, apps, licenses, logins), the IMI applies the UMS administrator permissions and can check live whether a device is reachable. Both together work best.

## Prerequisites

| What | Needed |
|---|---|
| UMS | IGEL UMS 12. The database tools work with every license. The IMI needs a license at **Standard or higher**, on the Essential tier every IMI request answers 403 |
| UMS database | A read-only login that you create with the scripts in [`sql/`](../sql/) or the setup wizard. SQL Server, PostgreSQL or the embedded database. Direct database access is not supported by IGEL, see [Safety](safety.md#safety) |
| UMS account | For the IMI: a UMS administrator for igel-mcp with Browse and Read on Devices and Profiles, no global permissions, see [Setup (IMI)](setup-by-hand.md#setup-imi) |
| Network | Direct setup: the PC with igel-mcp reaches the database server and, for the IMI, the UMS web port (usually TCP 8443). Server mode: the admin PCs reach the UMS server on one HTTPS port (8765 by default), nothing else |
| UMS certificate | Nothing to prepare. A certificate from an internal CA or a self-signed one is accepted in the setup wizard |
| PC | Windows 11 or Windows Server 2025, x64, for the installer and the setup wizard. Administrator rights for the installation and for server mode. Linux and macOS: Python 3.10 or later, set up by hand |
| WebView2 | The setup wizard needs the Microsoft Edge WebView2 Runtime. It is part of Windows 11 and Windows Server 2025. On older Windows versions install it from [Microsoft](https://developer.microsoft.com/microsoft-edge/webview2/) |
| AI app | One that can start a local MCP server: Claude Desktop, the ChatGPT desktop app or Codex, GitHub Copilot in VS Code or the Copilot CLI, Gemini CLI. Web-only assistants cannot |

Nothing is installed on the thin clients or other IGEL OS devices. On the UMS server something is installed only in server mode.

## Quick start

> [!NOTE]
> This quick start sets up igel-mcp on your admin PC. If your UMS uses the embedded database, or its database can only be reached from the UMS server itself, you need [server mode](server-mode.md) instead: igel-mcp then runs on the UMS server and your PC connects to it.

For the most common case: a Windows admin PC with an AI app (Claude Desktop, ChatGPT, GitHub Copilot or Gemini CLI), the UMS on SQL Server. Setup takes about ten minutes, no config file to edit.

1. **Install:** download `igel-mcp-<version>-setup.exe` from the [latest release](https://github.com/rmagasi/igel-mcp/releases) and run it. It installs igel-mcp into `C:\Program Files\igel-mcp` (Options changes the folder), nothing else, no restart. The installer is signed from version 0.1.4. The certificate is new, so Windows may still warn for a while: Edge says "isn't commonly downloaded" (arrow next to Delete, Keep anyway), and at the start Windows may show "Windows protected your PC" (More info, Run anyway). The release has a `SHA256SUMS` file to check the download against.
2. **Start the setup wizard:** Launch on the last page of the installer, or later from the Start menu, "Configure igel-mcp". It asks you to confirm the [disclaimer](../README.md#license-and-disclaimer) first, then:
   - **Data source:** "Directly from the UMS database and/or the IMI", then Microsoft SQL Server, and the IMI if you want live checks on devices.

     ![Setup wizard, first page: the own-risk notice, the data source and the switches for IMI and login history](img/wizard-data-source.png)

   - **Database:** if the Microsoft ODBC Driver 18 for SQL Server is missing, **Install driver** downloads it from Microsoft, checks it against the pinned version and installs it (Windows asks once for administrator rights). Then the server name as your PC reaches it, database and schema (UMS Administrator > Datasource, see [step 2 of the SQL Server setup](setup-by-hand.md#setup-sql-server)). **Create read-only login** creates `mcp_reader` with a generated password if you have a SQL sysadmin account at hand. Otherwise your DBA runs the script from [step 3 of the SQL Server setup](setup-by-hand.md#setup-sql-server) and gives you the password. **Test connection** checks it, Next needs a passing test.
   - **IMI:** the UMS address with the web port, usually `https://<UMS server>:8443`, and a UMS account with Browse and Read on Devices and Profiles ([Setup (IMI)](setup-by-hand.md#setup-imi), steps 1 and 2). **Check certificate** offers to trust an internal or self-signed UMS certificate, **Test IMI** checks the login.
   - **AI apps:** the apps found on your PC are switched on. Each gets an entry named `igel`, other entries stay, and a backup of every file is made. See [Connect AI apps](ai-apps.md).
   - **Finish** writes the settings to `%APPDATA%\igel-mcp\igel-mcp.env` (addresses and names only) and the passwords to the Windows Credential Manager of your account.
3. **Restart the AI app** completely (Claude Desktop: tray icon > Quit, then start it again).
4. **Ask:** "How many devices does the UMS have, and how many are online?"

Run the wizard again at any time to change a setting, it starts from your current values. Prefer to set it up by hand, or igel-mcp runs on Linux? [Setup by hand](setup-by-hand.md) shows every step.

Add the [skill](tools.md#skill) to Claude as well, it teaches Claude which tool answers which question.

---

Back to the [README](../README.md).
