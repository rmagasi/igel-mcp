# <img src="assets/brand/igel-mcp-256.png" width="40" alt="" align="top"> igel-mcp

**Website:** [igel-mcp.com](https://igel-mcp.com)

An MCP server that lets AI assistants (Claude, ChatGPT, GitHub Copilot, Gemini CLI and other MCP clients) answer questions about an IGEL UMS and its IGEL OS 12 devices: which devices are online, which setting really applies on a device and why, which licenses expire, how the UMS is structured. Read-only by design, it cannot change the UMS or a device.

It reads the UMS database (PostgreSQL, SQL Server or the embedded database) and the IGEL Management Interface (IMI), tested against UMS 12.15.100.

> **Status:** first release, a preview, not production ready. Tested in a lab against UMS 12.15.100 with IGEL OS 12.10, see [Tested with](#tested-with), not yet against a large real fleet. Expect issues, and please [report them](https://github.com/rmagasi/igel-mcp/issues) so they get fixed.

> [!IMPORTANT]
> **Use version 0.1.2 or later.** The setup wizard of 0.1.0 could stop the workspace of Claude Desktop (Cowork, code execution) from starting. The setup of 0.1.0 and 0.1.1 could leave a broken install when it updated while an AI app was open. Both are fixed, repair steps for an affected PC: [Troubleshooting](docs/troubleshooting.md).

> [!WARNING]
> **Use at your own risk.** igel-mcp is a personal open-source project, not a product of IGEL, Anthropic, OpenAI, Microsoft or Google, and none of them support it. It comes as is, without any warranty, and the author is not liable for any damage, data loss, outage or cost from using it. Read the full [disclaimer](#license-and-disclaimer) before you connect it to a UMS.

## Which setup fits

Decide this first. igel-mcp runs in one of two places: on your admin PC next to the AI app, or on the UMS server in [server mode](#server-mode). Where your UMS keeps its database decides which one you need:

| Your UMS | Where igel-mcp runs | Start with |
|---|---|---|
| Database on SQL Server or PostgreSQL, UMS on Windows or Linux | On your admin PC, next to your AI app | [Quick start](#quick-start) |
| Embedded database (no external database), UMS on Windows or Linux | On the UMS server, as a service. The AI app on your PC connects over HTTPS | Windows: [Server mode](#server-mode) with the setup wizard. Linux: [Setup (embedded database)](docs/setup-by-hand.md#setup-embedded-database), then [Server mode](#server-mode) by hand |
| Any UMS with a Standard license or higher, no database access wanted | On your admin PC, IMI only | [Quick start](#quick-start), choose "No database, IMI only" |
| Users who are not full UMS administrators | IMI only, each with their own UMS account | Permission-bound mode, see [Safety](#safety) |

The database gives the most detail (effective settings, apps, licenses, logins), the IMI applies the UMS administrator permissions and can check live whether a device is reachable. Both together work best.

## Prerequisites

| What | Needed |
|---|---|
| UMS | IGEL UMS 12. The database tools work with every license. The IMI needs a license at **Standard or higher**, on the Essential tier every IMI request answers 403 |
| UMS database | A read-only login that you create with the scripts in [`sql/`](sql/) or the setup wizard. SQL Server, PostgreSQL or the embedded database. Direct database access is not supported by IGEL, see [Safety](#safety) |
| UMS account | For the IMI: a UMS administrator for igel-mcp with Browse and Read on Devices and Profiles, no global permissions, see [Setup (IMI)](docs/setup-by-hand.md#setup-imi) |
| Network | Direct setup: the PC with igel-mcp reaches the database server and, for the IMI, the UMS web port (usually TCP 8443). Server mode: the admin PCs reach the UMS server on one HTTPS port (8765 by default), nothing else |
| UMS certificate | Nothing to prepare. A certificate from an internal CA or a self-signed one is accepted in the setup wizard |
| PC | Windows 11 or Windows Server 2025, x64, for the installer and the setup wizard. Administrator rights for the installation and for server mode. Linux and macOS: Python 3.10 or later, set up by hand |
| WebView2 | The setup wizard needs the Microsoft Edge WebView2 Runtime. It is part of Windows 11 and Windows Server 2025. On older Windows versions install it from [Microsoft](https://developer.microsoft.com/microsoft-edge/webview2/) |
| AI app | One that can start a local MCP server: Claude Desktop, the ChatGPT desktop app or Codex, GitHub Copilot in VS Code or the Copilot CLI, Gemini CLI. Web-only assistants cannot |

Nothing is installed on the devices. On the UMS server something is installed only in server mode.

## Quick start

> [!NOTE]
> This quick start sets up igel-mcp on your admin PC. If your UMS uses the embedded database, or its database can only be reached from the UMS server itself, you need [server mode](#server-mode) instead: igel-mcp then runs on the UMS server and your PC connects to it.

For the most common case: a Windows admin PC with an AI app (Claude Desktop, ChatGPT, GitHub Copilot or Gemini CLI), the UMS on SQL Server. Setup takes about ten minutes, no config file to edit.

1. **Install:** download `igel-mcp-<version>-setup.exe` from the [latest release](https://github.com/rmagasi/igel-mcp/releases) and run it. It installs igel-mcp into `C:\Program Files\igel-mcp` (Options changes the folder), nothing else, no restart. The installer is not signed yet, so Windows shows "Windows protected your PC": More info > Run anyway. The release has a `SHA256SUMS` file to check the download against.
2. **Start the setup wizard:** Launch on the last page of the installer, or later from the Start menu, "Configure igel-mcp". It asks you to confirm the [disclaimer](#license-and-disclaimer) first, then:
   - **Data source:** "Directly from the UMS database and/or the IMI", then Microsoft SQL Server, and the IMI if you want live checks on devices.

     ![Setup wizard, first page: the own-risk notice, the data source and the switches for IMI and login history](docs/img/wizard-data-source.png)

   - **Database:** if the Microsoft ODBC Driver 18 for SQL Server is missing, **Install driver** downloads it from Microsoft, checks it against the pinned version and installs it (Windows asks once for administrator rights). Then the server name as your PC reaches it, database and schema (UMS Administrator > Datasource, see [step 2 of the SQL Server setup](docs/setup-by-hand.md#setup-sql-server)). **Create read-only login** creates `mcp_reader` with a generated password if you have a SQL sysadmin account at hand. Otherwise your DBA runs the script from [step 3 of the SQL Server setup](docs/setup-by-hand.md#setup-sql-server) and gives you the password. **Test connection** checks it, Next needs a passing test.
   - **IMI:** the UMS address with the web port, usually `https://<UMS server>:8443`, and a UMS account with Browse and Read on Devices and Profiles ([Setup (IMI)](docs/setup-by-hand.md#setup-imi), steps 1 and 2). **Check certificate** offers to trust an internal or self-signed UMS certificate, **Test IMI** checks the login.
   - **AI apps:** the apps found on your PC are switched on. Each gets an entry named `igel`, other entries stay, and a backup of every file is made. See [Connect AI apps](docs/ai-apps.md).
   - **Finish** writes the settings to `%APPDATA%\igel-mcp\igel-mcp.env` (addresses and names only) and the passwords to the Windows Credential Manager of your account.
3. **Restart the AI app** completely (Claude Desktop: tray icon > Quit, then start it again).
4. **Ask:** "How many devices does the UMS have, and how many are online?"

Run the wizard again at any time to change a setting, it starts from your current values. Prefer to set it up by hand, or igel-mcp runs on Linux? [Setup by hand](docs/setup-by-hand.md) shows every step.

Add the [skill](#skill) to Claude as well, it teaches Claude which tool answers which question.

## Example questions

| Ask | Answered by |
|---|---|
| How many devices are online, and which IGEL OS versions run in the fleet? | `ums_summary`, `ums_os_versions` |
| Which keyboard layout applies on tc01, and where does it come from? | `ums_effective_settings` |
| Which devices carry settings made on the device itself instead of in a profile? | `ums_device_settings_report` |
| Which profile sets the wallpaper, where is the time zone configured? | `ums_find_setting` |
| What differs between these two profiles, why do these two devices behave differently? | `ums_compare_profiles`, `ums_compare_devices` |
| What is left lying around: unused profiles, empty directories, devices no profile reaches? | `ums_hygiene_report` |
| Which profiles reach the most devices, what would a change to this profile touch? | `ums_profile_usage` |
| Is the fleet on one version, which devices are behind? | `ums_version_spread` |
| Which licenses expire in the next 30 days? | `ums_license_overview` |
| Which apps failed to install, and on which devices? | `ums_app_overview`, `ums_get_device` |
| Is tc02 reachable right now? | `imi_device_online` |
| Who logged in on tc01 last week? | `ums_login_history` |
| How many devices are in Site-05, including all subdirectories? | `ums_directory_tree` |
| Document this UMS: directories, profiles, assignments, views | several tools, with the documentation template of the skill |

## Tools

Database tools:

| Tool | Answers |
|---|---|
| `ums_summary` | UMS version, device count, online devices, directories, profiles, views |
| `ums_list_devices` | Devices with IP, OS version, online state, directory, with filters |
| `ums_get_device` | Everything about one device: hardware, profiles, apps, licenses, adapters, attributes |
| `ums_directory_tree`, `ums_devices_in_directory` | Directory structure and the devices below a directory |
| `ums_list_profiles`, `ums_profile_settings` | Profiles, where they are assigned, their settings |
| `ums_effective_settings` | Which value actually applies on a device and where it comes from, following the UMS profile priority rules (verified against the Web App) |
| `ums_device_settings_report` | Fleet-wide: settings stored on devices themselves, per setting and per device, each marked active or overridden by a profile |
| `ums_find_setting` | Where a setting is set in the whole UMS: every profile with its value, and the devices that carry it themselves |
| `ums_compare_profiles` | Two profiles side by side: settings only one sets, settings with different values |
| `ums_compare_devices` | Two devices side by side: effective values and sources that differ, profiles only one of them gets |
| `ums_hygiene_report` | Profiles assigned nowhere or without settings, directories without devices, devices no profile reaches, app installations with errors |
| `ums_profile_usage` | Per profile: devices reached directly and through directories, and the directories it is assigned to |
| `ums_version_spread` | IGEL OS and app versions with device counts, the most common version and the devices on another one |
| `ums_list_views` | Saved views and their filters |
| `ums_os_versions`, `ums_app_overview`, `ums_license_overview` | Fleet overviews, licenses expiring soon |
| `ums_login_history` | User logins on devices. Personal data, off by default, see [What leaves your network](#what-leaves-your-network) |
| `db_list_tables`, `db_describe_table`, `db_find_columns`, `db_sample_rows` | Explore the UMS database |
| `db_query` | One read-only SELECT for anything else |
| `db_schema_map` | The map of the UMS tables ([docs](docs/schema-map-ums-12.15.100.md)) |

IMI tools:

| Tool | Answers |
|---|---|
| `imi_list_devices`, `imi_get_device` | Devices, and one device with hardware, network adapters, custom attributes |
| `imi_device_online` | Live check: is the device reachable right now (the UMS contacts it) |
| `imi_device_profiles` | Profiles of a device in the priority order the UMS computes |
| `imi_directory_tree`, `imi_devices_in_directory` | Directory structure, devices below a directory |
| `imi_list_profiles`, `imi_profile_assignments` | Profiles and where they are assigned |
| `imi_list_firmwares` | Firmware versions with device counts |
| `imi_login_history` | User logins on devices. Personal data, off by default |
| `imi_assets` | Asset inventory (peripherals) and its history |

Configure the database, the IMI or both, igel-mcp only offers the tools of the configured sources. Online state comes from the UMS, only `imi_device_online` asks the UMS to contact a device. Long lists stop at 200 rows and say so, the overview tools give totals.

## Safety

- **Read-only three times:** a database role with SELECT only, read-only sessions, and a SQL check that lets exactly one SELECT through (no writes, no second statement, no server functions).
- **Secrets stay out:** keys, passwords, tokens and license keys are locked at column level in the database ([sql/mcp_reader_column_lock.sql](sql/mcp_reader_column_lock.sql)). Encrypted settings such as Wi-Fi keys are masked in every result.
- **Embedded database:** Derby cannot lock single columns. igel-mcp refuses every query that touches a secret column there (also behind an alias or a function). On a table with secret columns it also refuses `SELECT *` and column lists on a table alias, the two ways to read a column without naming it, marks those columns unreadable and masks them in sample rows. Writes are refused by the read-only Derby user itself.
- **Other UMS versions:** the list of secret columns and the column lock scripts come from the tested UMS schema version. igel-mcp also carries the list of all tables and columns of that version, and `db_query`, `db_sample_rows` and `db_describe_table` read only what is on it: a table or column a UMS update adds is refused, or hidden behind a `SELECT *`, until igel-mcp was updated. Known data keeps working. On any other version than the tested one the database tools also say so in every answer. `IGEL_MCP_SCHEMA_CHECK=strict` makes them refuse until igel-mcp is updated. `igel-mcp --check` shows it too
- **SQL Server:** has no read-only session setting, so read-only comes from permissions: `db_datareader` plus `DENY SELECT` on the secret columns ([sql/mssql_mcp_reader.sql](sql/mssql_mcp_reader.sql)). igel-mcp also connects with `ApplicationIntent=ReadOnly` and rolls back every statement.
- **IMI:** GET only, on a list of documented resources, plus login and logout. The `shadow` facet is never requested (it hands out the credentials for VNC remote control). The `online` facet contacts the device and is only used for one device at a time. The UMS account's permissions apply.
- **Limits:** statement timeout and row cap on every query.
- Direct database access is not supported by IGEL. Use a dedicated read-only role, and at customers only with the database owner's approval.
- **UMS permissions:** the database role reads the whole UMS (except the locked secrets), whatever an administrator may see in the UMS, so database mode is for full UMS administrators only. For everyone else use permission-bound mode: IMI tools only, under the person's own UMS account, so the UMS shows exactly what that account may see.

## What leaves your network

igel-mcp itself talks only to your UMS database and your UMS. The AI app you connect sends the tool results to its AI provider, like everything else in the conversation. Depending on your questions that includes:

- device names, IP and MAC addresses, serial numbers, hardware and firmware details
- directory and profile names, their assignments and their settings
- custom device attributes and asset data (monitors, USB and Bluetooth devices)
- names of UMS administrator accounts and the structure of your UMS
- with the login history switched on: which user signed in on which device and when. This is personal data. Check your data protection rules, and where they apply your works council, before you switch it on

The login history is off by default: the tools `ums_login_history` and `imi_login_history` are not offered, and `db_query` and `db_sample_rows` refuse the login table. Switch it on in the setup wizard (Login history) or with `IGEL_MCP_ENABLE_TOOLS=ums_login_history,imi_login_history`. `IGEL_MCP_DISABLE_TOOLS` switches any tool off, for example `db_query,db_sample_rows` if the AI app should only use the fixed tools.

Not sent: passwords, keys and encrypted settings (locked or masked), and nothing at all unless the AI app calls a tool. No telemetry, no update checks. The setup wizard contacts Microsoft once if you let it download the ODBC driver, see [docs/install-terms.md](docs/install-terms.md).

## Install

- **Windows, setup.exe** (recommended): `igel-mcp-<version>-setup.exe` from the GitHub release installs igel-mcp and the setup wizard, see the [quick start](#quick-start). No Python needed. The Microsoft ODBC Driver 18 for SQL Server is only needed for a UMS database on SQL Server: the wizard installs it when you choose SQL Server, or run `igel-mcp odbc install` (both download the pinned version from Microsoft, check it and accept Microsoft's license terms on your behalf, see [docs/install-terms.md](docs/install-terms.md)). `igel-mcp odbc status` shows whether it is there.
- **Windows, MSI** for software deployment (Intune, Configuration Manager): `igel-mcp-<version>-x64.msi`, per machine. Install the [Microsoft ODBC Driver 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server) first for SQL Server. Silent: `msiexec /i igel-mcp-<version>-x64.msi /qn` (optionally `INSTALLFOLDER="D:\Tools\igel-mcp"`), setup.exe takes `/quiet InstallFolder="..."`. Each user then runs "Configure igel-mcp" once, settings and passwords are per user.
- **Windows, ZIP** (no installation): unpack `igel-mcp-<version>-windows-x64.zip`, for example into `C:\Program Files`, it holds the folder `igel-mcp` with `igel-mcp.exe` and `igel-mcp-configure.exe`. Install the ODBC driver yourself.
- **With Python 3.10 or later** (Linux, macOS, Windows): `uv tool install "igel-mcp[mssql] @ git+https://github.com/rmagasi/igel-mcp"`, with the extras you need: `mssql` for SQL Server, `derby` for the embedded database. PostgreSQL needs no extra. uv puts the program in its tool folder (`uv tool dir --bin` shows it, on Windows usually `%USERPROFILE%\.local\bin\igel-mcp.exe`). On Windows `igel-mcp-configure` starts the setup wizard. See [uv](https://docs.astral.sh/uv/).

The Windows files are not signed yet. Why, how to check a download, and what igel-mcp sends where: [Code signing policy](docs/code-signing-policy.md). The licenses of the software inside the Windows package are in `THIRD-PARTY-NOTICES.txt` in the install folder.

setup.exe and the MSI add the install folder to the system `PATH`, so `igel-mcp` works in a new PowerShell window. They upgrade an older version in place.

> [!NOTE]
> Setup ends a running igel-mcp during an update, and in server mode stops the service and starts it again. Restart your AI apps afterwards, so they find igel-mcp again (Claude Desktop: quit it from the tray icon, then start it). On a server, run the MSI from an elevated prompt or use setup.exe. Versions 0.1.0 and 0.1.1 did not do this: if igel-mcp no longer starts after an update with one of them, see [Troubleshooting](docs/troubleshooting.md#igel-mcp-no-longer-starts-after-an-update).

### Uninstall

Uninstall in Settings > Apps: the program goes, and with it what is useless without it: the Windows service and the firewall rule of server mode, and the `igel` entry in the AI apps of the user who uninstalls (a backup of each config file is kept). Your settings in `%APPDATA%\igel-mcp` and the passwords in the Credential Manager stay for a later reinstall. To remove those too, run `igel-mcp cleanup --data` before uninstalling, on a server `igel-mcp cleanup --data --server` as administrator, which also removes `%ProgramData%\igel-mcp`. Other users of the same PC keep their own entries and data, each runs `igel-mcp cleanup --data` once before the uninstall. The ODBC driver stays too, other software may use it.

## Server mode

For a UMS whose database is only reachable on the UMS server (the embedded database, or a database firewalled to the UMS), igel-mcp runs there and MCP clients connect over HTTPS. Opt-in, it adds a listening port on the UMS server.

### With the setup wizard (Windows)

On the UMS server:

1. Run `igel-mcp-<version>-setup.exe` there and start the wizard (Launch, or "Configure igel-mcp" in the Start menu). It sees the UMS and asks who uses igel-mcp: choose **AI apps on other PCs**, then **Next (as administrator)** (the service, `%ProgramData%\igel-mcp` and the firewall rule need it).

   ![Setup wizard on the UMS server: server mode chosen](docs/img/wizard-server-role.png)

2. **Database:** the values come from the UMS itself (`umsadmin-cli db show` of the active data source). For the embedded database, **Create read-only user** connects once as `rmlogin` and creates `mcp_reader` with read-only access, the `rmlogin` password is not stored. For SQL Server, **Create read-only login** works as in the [quick start](#quick-start). The IMI is optional, as on a PC.

   ![Setup wizard, database page with the values taken from the UMS](docs/img/wizard-server-database.png)

3. **Certificate:** a PFX file from your CA, or a self-signed certificate for a lab (the clients then get its public part with their client file). **Address for clients** is the name the admin PCs use, it must be in the certificate.
4. **Clients:** one per admin PC or person. Each gets a token and a **client file** (`<name>.igelmcp`) with the address, the token and, for a self-signed certificate, its public part. The token in the file is encrypted (scrypt, AES-256-GCM) with a **passphrase** that the wizard makes and shows once when you save the file. Copy the file to the admin PC and give the admin the passphrase on another way, for example by phone or chat, never in the same mail. **Own UMS account** makes the client permission-bound (IMI only, under that person's UMS account). The server keeps only a hash of each token, **Remove** locks a client out.

   ![Setup wizard, clients page: one client and the fields for a new one](docs/img/wizard-server-clients.png)

5. **Port and firewall:** port 8765 unless you choose another, and the addresses of the admin PCs. The wizard creates the firewall rule "igel-mcp server mode" for these addresses only, never for everyone.

   ![Setup wizard, port and firewall page](docs/img/wizard-server-network.png)

6. **Finish** writes `%ProgramData%\igel-mcp\config\server.env`, puts the passwords in the encrypted machine store, installs or restarts the service `igel-mcp` and tests it with a temporary token, which is removed afterwards.

Run the wizard again as administrator to add or remove clients, or to change the certificate or the port.

On each admin PC: run setup.exe, then double-click the client file. The wizard opens with the file loaded: tick the risk box, **Next**, enter the **passphrase**, **Import**, then **Test connection**. Finish puts the token (and for a permission-bound client your UMS password) in the Credential Manager, deletes the client file and adds `igel-mcp --env-file <settings file> connect` to the AI apps you pick.

| First page | Client file read | AI apps |
|---|---|---|
| ![Setup wizard on an admin PC: data from an igel-mcp server](docs/img/wizard-client-data-source.png) | ![Setup wizard, the client file is read and the server address filled in](docs/img/wizard-client-file.png) | ![Setup wizard, AI apps page](docs/img/wizard-ai-apps.png) |

Without the wizard window, for scripts and software deployment:

```powershell
# as the user who will use igel-mcp, not as SYSTEM. Asks for the passphrase without showing it.
igel-mcp client import C:\path\pc1.igelmcp --accept-risk --apps claude
```

The command tests the connection, stores the token in the Credential Manager of that user, writes the settings, registers igel-mcp in the AI apps and deletes the file. Exit code 0 means done, 1 means nothing was changed. In a terminal the command asks for the passphrase. For an unattended run it is read from `IGEL_MCP_CLIENT_PASSPHRASE` or from stdin with `--passphrase-stdin`. It is never an argument, because arguments show up in process lists and deployment logs. Each client has its own token, so a rollout needs one file and passphrase per PC or person.

`igel-mcp-setup.exe ClientFile="C:\path\pc1.igelmcp"` starts the wizard at the end of the installation with that file loaded. Without the parameter everything works as before.

### By hand (Windows and Linux)

1. A TLS certificate for the server name (PEM, chain plus key). Without one igel-mcp only listens on 127.0.0.1.
2. A token per client: `igel-mcp token new <client>` prints the token for the client and a `name:hash` entry for the server. The server keeps only the hash, remove the entry to revoke a client. For a permission-bound client create the token with `--imi`. That client sends its own UMS account with every request (`IGEL_MCP_CONNECT_UMS_USER` and `IGEL_MCP_CONNECT_UMS_PASSWORD` in its env file), the server stores no personal passwords.
3. A settings file readable by Administrators, SYSTEM and the run account only: database settings plus `IGEL_MCP_HTTP_*` (table below).
4. Run it as a Windows service: `igel-mcp.exe service install --start` registers the service `igel-mcp` (account `NT SERVICE\igel-mcp`, delayed automatic start, restart on failure) and creates `%ProgramData%\igel-mcp` with `config\server.env`, `tls` and `logs`, readable by Administrators, SYSTEM and the service only. `service status|stop|start|remove` manage it. The service needs the packaged igel-mcp.exe (Install on Windows), a Python install runs server mode in the foreground with `igel-mcp --env-file <file> serve`.
   On Linux run it as a systemd service under its own account (tested on Ubuntu 24.04 with the embedded database, including a reboot). Install uv and igel-mcp for all users as root, so the service account can run it:
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh
   export UV_TOOL_DIR=/opt/igel-mcp/tools UV_TOOL_BIN_DIR=/usr/local/bin UV_PYTHON_INSTALL_DIR=/opt/igel-mcp/python
   uv tool install "igel-mcp[derby] @ git+https://github.com/rmagasi/igel-mcp"
   useradd --system --no-create-home --shell /usr/sbin/nologin igel-mcp
   install -d -m 750 -o root -g igel-mcp /etc/igel-mcp
   install -m 640 -o root -g igel-mcp server.env /etc/igel-mcp/server.env
   ```
   ```ini
   # /etc/systemd/system/igel-mcp.service
   [Unit]
   Description=igel-mcp read-only MCP server for IGEL UMS
   After=network-online.target
   Wants=network-online.target

   [Service]
   User=igel-mcp
   Group=igel-mcp
   ExecStart=/usr/local/bin/igel-mcp --env-file /etc/igel-mcp/server.env serve
   Restart=on-failure
   NoNewPrivileges=yes
   ProtectSystem=strict
   ProtectHome=yes
   PrivateTmp=yes
   LogsDirectory=igel-mcp

   [Install]
   WantedBy=multi-user.target
   ```
   Put the certificate and key under `/etc/igel-mcp` too (key `640`, group `igel-mcp`), set `IGEL_MCP_HTTP_LOG=/var/log/igel-mcp/server.log`, then `systemctl daemon-reload` and `systemctl enable --now igel-mcp`.
5. Open the port in the firewall (Windows firewall, or `firewalld`/`ufw` on Linux) for the admin workstations only.
6. On the workstation: a settings file with `IGEL_MCP_CONNECT_URL=https://<server>:8765/mcp` and, for a private CA, `IGEL_MCP_CONNECT_CA_FILE`, the token in the Credential Manager with `igel-mcp secret set IGEL_MCP_CONNECT_TOKEN` (Linux and macOS: `IGEL_MCP_CONNECT_TOKEN` in the file, `chmod 600`). The AI app entry is the one from [Connect AI apps](docs/ai-apps.md) with `connect` after the settings file:

   ```json
   "igel": {
     "command": "C:\\Program Files\\igel-mcp\\igel-mcp.exe",
     "args": ["--env-file", "C:\\Users\\<you>\\AppData\\Roaming\\igel-mcp\\igel-mcp.env", "connect"]
   }
   ```

Every request without a valid token gets a 401 before it reaches MCP. The Host header must be one of `IGEL_MCP_HTTP_NAMES`. The log has one line per call (client, tool, outcome, duration) and never the arguments or results.

## Documentation

The README covers the start. The rest is in [`docs/`](docs/):

| Topic | What is in it |
|---|---|
| [Setup by hand](docs/setup-by-hand.md) | Every step without the wizard: SQL Server, PostgreSQL, the embedded database, the IMI, Linux |
| [Connect AI apps](docs/ai-apps.md) | The entry for Claude Desktop, ChatGPT, GitHub Copilot and Gemini CLI, and where each app keeps its file |
| [Configuration](docs/configuration.md) | Every setting of the env file |
| [Troubleshooting](docs/troubleshooting.md) | Messages you may see and what to do |
| [Code signing policy](docs/code-signing-policy.md) | The Windows files are not signed yet: how to check a download, how signing will work, and the privacy statement |

## Tested with

| What | Version | How |
|---|---|---|
| UMS | 12.15.100 on Windows Server 2025 and on Ubuntu 24.04, Enterprise license | Lab, by hand and with the lab tests in `tests/lab` |
| UMS database | SQL Server 2025, PostgreSQL 16, the embedded database (Apache Derby 10.17), each with the same UMS data. Note: IGEL lists SQL Server 2017, 2019 and 2022 for UMS 12.15.100, the lab ran 2025 | Lab, every database tool on all three |
| IGEL OS | 12.10.1 | Three virtual devices |
| Server mode | Windows Server 2025 as the UMS server, Windows 11 as admin PC | By hand: setup, re-apply, upgrade, uninstall, client files |
| Setup wizard and installer | Windows 11, Windows Server 2025 | By hand on clean virtual machines, install tests in CI |
| AI apps | Claude Desktop | By hand. ChatGPT, GitHub Copilot and Gemini CLI entries are written as their vendors document, less tested |

Not tested: SQL Server 2017 to 2022, other UMS versions (the database tools say so and can refuse, see [Safety](#safety)), UMS High Availability and Distributed UMS, IGEL Cloud Gateway, fleets beyond the lab and a generated test fleet. Reports are welcome as issues.

## Skill

[`skills/igel-ums`](skills/igel-ums/SKILL.md) is an Agent Skill for Claude that goes with the server: which tool answers which question, how to read the data, the IGEL concepts and profile priority rules, troubleshooting playbooks and a template for documenting an environment. Add it to Claude as a skill (upload the folder, or copy it into your skills directory). The server also serves the skill itself over MCP (SEP-2640 Skills Extension): resources under `skill://igel-ums/...` plus `skills/list` and `skills/get`, so hosts that support the extension load the version that matches the installed tools. Few hosts read MCP-served skills yet, the copy in the repo stays for them.

## Roadmap

- Windows authentication for server mode
- Oracle and Azure SQL Managed Instance, the other databases the UMS supports

## Development

```bash
uv sync --extra dev --extra derby --extra mssql
uv run pytest tests/unit                      # no database needed
IGEL_MCP_LAB_ENV=/path/lab.env IGEL_MCP_DB_HOST=... uv run pytest tests/lab
uv run pytest tests/package                   # needs IGEL_MCP_EXE, the built igel-mcp.exe
```

The Windows package is built by the GitHub Actions workflow on every version tag, or locally: `packaging/windows/build.ps1` makes the exes and the ZIP, `packaging/windows/build-installer.ps1` the MSI and setup.exe with the [WiX Toolset](https://wixtoolset.org/) v7. `packaging/windows/test-installer.ps1` tests install, upgrade and uninstall, on a throwaway machine only (CI runs it). The logo sources and the script that renders the icons are in `assets/brand`.

## License and disclaimer

Apache License 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE).

**Code signing policy:** see [docs/code-signing-policy.md](docs/code-signing-policy.md). The Windows files are not signed yet, check downloads against the `SHA256SUMS` file of the release.

**Use at your own risk.** igel-mcp is a personal open-source project, built and tested in a lab in the author's own time. It is not a product of IGEL Technology, Anthropic, OpenAI, Microsoft or Google, and none of them support it.

- This content is without any warranty or support by IGEL Technology.
- THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
- Test in non-production environment and have backups and a plan to restore from backup.

The license terms that apply are sections 7 and 8 of the Apache License 2.0.

igel-mcp only reads, but it connects to your UMS database and IMI with the accounts you give it, and the AI app you connect sends what igel-mcp reads to that app's provider. Try it in a lab first, check what your AI provider does with the data, and follow your organisation's rules before you point it at a production UMS. The installer and the setup wizard ask you to confirm this.

Not affiliated with or endorsed by IGEL Technology GmbH. IGEL is a trademark of IGEL Technology GmbH. Claude, ChatGPT, GitHub Copilot and Gemini are trademarks of their owners.
