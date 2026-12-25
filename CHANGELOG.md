# Changelog

All notable changes to igel-mcp. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- **Documentation:** the pages describe the warning Edge shows after the download of a newly signed file ("isn't commonly downloaded") and the question setup asks during an update when igel-mcp is still running
- **Releases are normal GitHub releases from now on,** no longer marked as pre-release

## [0.1.4] - 2026-12-24

### Added

- **The Windows files are signed.** `igel-mcp.exe`, `igel-mcp-configure.exe`, the MSI and setup.exe carry a signature of "Open Source Developer Robert Daniel Magasi" (certificate from Certum), "Unknown publisher" is gone. The certificate is new, so Windows may still show "Windows protected your PC" for a while (More info > Run anyway). How signing works and how to check a download: [Code signing policy](docs/code-signing-policy.md)

## [0.1.3] - 2026-12-22

### Added

- **igel-mcp is on PyPI and in the official MCP Registry.** From this version on, every release is also published as the Python package `igel-mcp` on PyPI and listed in the MCP Registry as `io.github.rmagasi/igel-mcp`. On Windows the installer stays the recommended way.

### Changed

- **Tool descriptions say which source a tool reads and when to prefer it.** The `ums_` tools read the UMS database, the `imi_` tools go through the UMS and show only what the UMS account may see. Where both offer the same thing, each description now names its counterpart, so an AI app picks the right one. Sixteen descriptions are rewritten, among them the directory, profile and firmware tools.
- **The documentation is on [igel-mcp.com/docs](https://igel-mcp.com/docs/).** Six more README sections are pages under `docs/` now: get started, install, server mode, tools, safety and tested with. The README keeps the quick start and the list of pages. Messages of the program that pointed to a README section name the docs page instead.

### Security

- **Findings of the first code scan.** The certificate check of the setup names TLS 1.2 as its minimum (Python already used that minimum). The server no longer hashes a permission-bound client's UMS account for its session cache, the account itself is the key and stays in memory only.

## [0.1.2] - 2026-12-18

### Fixed

- **An update while igel-mcp was running could leave a broken install.** An AI app keeps `igel-mcp.exe` running in the background. It has no window, so on a PC with the policy `DisableAutomaticApplicationShutdown` Windows could not offer to close it, put the files off until a restart, and after the restart igel-mcp no longer started. Setup now ends a running igel-mcp itself before it replaces the files, no restart is needed. In server mode it stops the Windows service first and starts it again at the end. The last page of setup says to restart the AI apps. Repair for an affected PC: [Troubleshooting](docs/troubleshooting.md#igel-mcp-no-longer-starts-after-an-update)

### Changed

- **A failed update rolls back to the old version.** The old version is now removed inside the same transaction as the new one is installed
- **Server mode:** stopping the service needs an elevated setup. setup.exe and deployment tools are, a double-click on the MSI is not: start it from an elevated prompt on a server

## [0.1.1] - 2026-12-16

### Fixed

- **The setup wizard could break the workspace of Claude Desktop.** Version 0.1.0 wrote the Claude Desktop entry also into `%LOCALAPPDATA%\Packages\Claude_<id>\LocalCache\Roaming\Claude` and created that folder when it was missing. On a PC where Claude Desktop keeps its data in `%APPDATA%\Claude`, Claude Desktop then took the new folder for its data folder and its workspace (Cowork, code execution) no longer started. igel-mcp now writes only into folders that Claude Desktop made itself, and refuses with a clear message when there is none yet. The igel tools and normal chats were not affected. Repair for an affected PC: [Troubleshooting](docs/troubleshooting.md#claude-desktops-workspace-no-longer-starts-after-igel-mcp-010)

### Changed

- **Code signing:** the Windows files stay unsigned for now. The SignPath Foundation did not accept the application in December 2026 because the project is new, a new application follows later. The README and the code signing policy say so and point to the checksums
- **README is shorter:** setup by hand, the AI app entries, configuration and troubleshooting are pages under `docs/` now. The Windows ZIP and the install folder carry these pages and their pictures

## [0.1.0] - 2026-12-15

First release. Read-only MCP server for IGEL UMS 12 and IGEL OS 12 devices, tested against UMS 12.15.100.

### Added

- **Database module** for the UMS database on PostgreSQL, SQL Server and the embedded database (Apache Derby): 14 UMS tools (devices, directories, profiles, effective settings, apps, licenses, logins, views and more) and 6 generic tools to explore the schema and run a single SELECT
- **Device settings report** (`ums_device_settings_report`): which devices carry settings made on the device itself instead of in a profile, fleet-wide, with each one marked active or overridden by a profile
- **Setting finder** (`ums_find_setting`): where a setting is set in the whole UMS, every profile with its value and the devices that carry it themselves
- **Compare** (`ums_compare_profiles`, `ums_compare_devices`): what differs between two profiles, and why two devices behave differently (effective value and source per setting)
- **Hygiene report** (`ums_hygiene_report`): profiles assigned nowhere or without settings, directories without devices, devices no profile reaches, app installations with errors
- **Profile usage** (`ums_profile_usage`): how many devices each profile reaches, directly and through directories
- **Version spread** (`ums_version_spread`): IGEL OS and app versions across the fleet, with the devices that are not on the most common version
- **Setting locations:** tools that list settings add where each one sits in the Setup, for example "User Interface > Input > Keyboard", read from the configuration pages the UMS stores per app version
- **Embedded database, secret columns:** `db_query` refuses `SELECT *` and column lists on a table alias for tables that hold secret columns, and masks result columns by the tables a query reads. Before, both could return a secret column that was never named
- **A SQL login per installation:** on SQL Server the setup wizard creates `mcp_reader_<computer name>` instead of one shared `mcp_reader`, so a new password on one PC locks out no other. `igel-mcp sql mssql --login NAME` (and `sql postgres --login NAME`) write the script for a name of your choice
- **Server mode fails closed:** a call that cannot be tied to a client token is refused instead of running as a full client, and a permission-bound client never falls back to the server's own IMI account
- **Client tokens can end:** `igel-mcp token new <name> --days N` writes an entry with `until=YYYY-MM-DD`, the server refuses the token from the day after with a clear message. The server log gets one line per client and day ("active today"), so unused clients show up
- **Client file with an encrypted token:** the wizard encrypts the token in the client file (scrypt, AES-256-GCM) with a passphrase it makes and shows once. Address, name and mode are bound to the encrypted token, an edited file no longer opens. Older plain client files still import
- **Harder to take the wrong path in the wizard:** a double-click on a client file (`.igelmcp`) opens the wizard on the import, a new PC has to choose between "From an igel-mcp server" and "Directly from the UMS database" (nothing is preselected), and when a direct database test fails while the same host runs igel-mcp in server mode, the wizard says so and points to the client file path
- **Client file import without the wizard window:** `igel-mcp client import <file> --accept-risk` for scripts and software deployment in the user context, the passphrase comes from `IGEL_MCP_CLIENT_PASSPHRASE`, stdin or a prompt, never from an argument. `igel-mcp-setup.exe ClientFile="..."` starts the wizard with that file loaded
- **Login history is off by default:** `ums_login_history` and `imi_login_history` return personal data and are only offered when `IGEL_MCP_ENABLE_TOOLS` names them or the switch in the setup wizard is on. While it is off, `db_query` and `db_sample_rows` refuse the login table. `IGEL_MCP_DISABLE_TOOLS` switches any tool off
- **Setup wizard:** "Show content" shows the settings file before Finish writes it, and "Undo" takes igel-mcp out of the AI apps again
- **Windows package from the lock file:** the exe is built from the versions in `uv.lock` that the tests ran with, and carries `THIRD-PARTY-NOTICES.txt` with the licenses of everything inside
- **Uninstall cleans up:** the uninstaller removes the Windows service and firewall rule of server mode and the `igel` entry in the AI apps of the user who uninstalls, an upgrade leaves them alone. `igel-mcp cleanup` does the same by hand, with `--data` also stored token and passwords, settings and logs, with `--server --data` also `%ProgramData%\igel-mcp`
- **The data folder of the service must belong to the Administrators:** setup refuses a `%ProgramData%\igel-mcp` that another user created before or that is a link, sets the owner to the Administrators on everything in it and resets the permissions below it, also on every re-apply of an older setup
- **End date for a client in the wizard:** "Ends after" days when a client is added, the client list shows "until" and "ended"
- **Safer re-apply of server mode:** certificate and client entries are checked before the running service is stopped. When a later step or the self test fails, settings, certificate and machine secrets are put back and the service starts again
- **Known schema only:** `db_query`, `db_sample_rows` and `db_describe_table` read only tables and columns of the tested UMS schema (324 tables and views, 1763 columns). What a UMS update adds is refused or hidden until igel-mcp was updated
- **Schema version check:** on a UMS schema version igel-mcp was not tested with, every database answer carries a warning, or the database tools refuse (`IGEL_MCP_SCHEMA_CHECK=warn`, `strict` or `off`)
- **Safety in the database module:** only one SELECT passes, statement timeout and row cap on every query, 59 secret columns locked for the read-only role on PostgreSQL and SQL Server, refused and masked by igel-mcp on Derby
- **IMI module:** 11 tools on the IGEL Management Interface v3. GET only plus login and logout, the `shadow` facet is never requested, the `online` facet only for one device at a time
- **Permission-bound mode:** IMI tools only, under each person's own UMS account, so the UMS administrator permissions apply
- **Server mode:** igel-mcp on the UMS server over HTTPS with bearer tokens (the server keeps only their hashes), `igel-mcp connect` as the bridge for MCP clients on other machines
- **igel-ums skill**, also served over MCP (skills extension SEP-2640)
- **Windows package:** a ZIP that needs no Python, and a Windows service for server mode. A tested systemd unit for Linux in the README
- `igel-mcp sql mssql|postgres|derby` writes the setup script for the read-only database user, with database and schema names filled in. `--deny-only` renews the SQL Server column locks after a UMS update. The scripts ship with the package and the ZIP
- **Secret store on Windows:** passwords and tokens in the Windows Credential Manager, or for the service in a file encrypted with DPAPI in machine scope. `igel-mcp secret set|delete|list|import`, `--check` warns about passwords in plain text
- **Setup wizard** `igel-mcp configure` (program `igel-mcp-configure` on Windows): data source, database with connection test and creation of the read-only SQL Server login, IMI with certificate check, entries for Claude Desktop, ChatGPT (desktop app and Codex), GitHub Copilot (VS Code and Copilot CLI) and Gemini CLI with a backup of each file. For Claude Desktop the entry goes into every config location whose folder exists (classic, older and current MSIX). Settings in `%APPDATA%\igel-mcp`, passwords in the secret store. Windows 11 layout in the EUC Insights colours, Microsoft's Fluent UI Web Components in a WebView2 window
- **Windows installer:** `igel-mcp-<version>-setup.exe` installs igel-mcp and starts the wizard, the license terms shown in its window. Microsoft ODBC Driver 18 only when SQL Server is chosen: Install driver in the wizard or `igel-mcp odbc install` downloads the pinned version from Microsoft (its Microsoft signature verified by the build), checks the hash and installs it without closing running programs. `igel-mcp-<version>-x64.msi` for software deployment, per machine, folder of choice, on the `PATH`, upgrades in place. Built with WiX v7, install, upgrade and uninstall tested in CI
- **Server mode in the setup wizard:** on the UMS server the wizard takes the database values from the UMS, creates the read-only Derby user, imports a PFX or makes a self-signed certificate, manages clients with client files, sets the firewall rule for the admin PCs only, installs the service and tests it. On admin PCs the data source "An igel-mcp server" imports a client file
- Logo and icons
- Own-risk notice in the README, the installer and the first step of the wizard
- Connection errors that say what to check

### Known limitations

- No Windows authentication in server mode yet
- Oracle and Azure SQL Managed Instance are not supported
- Tested with UMS 12.15.100 only. IGEL does not document the database schema, so a UMS update can change it
- Direct database access is not supported by IGEL
