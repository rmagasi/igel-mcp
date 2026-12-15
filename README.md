# <img src="assets/brand/igel-mcp-256.png" width="40" alt="" align="top"> igel-mcp

An MCP server that lets AI assistants (Claude, ChatGPT, GitHub Copilot, Gemini CLI and other MCP clients) answer questions about an IGEL UMS and its IGEL OS 12 devices: which devices are online, which setting really applies on a device and why, which licenses expire, how the UMS is structured. Read-only by design, it cannot change the UMS or a device.

It reads the UMS database (PostgreSQL, SQL Server or the embedded database) and the IGEL Management Interface (IMI), tested against UMS 12.15.100.

> **Status:** preview. Tested in a lab against UMS 12.15.100 with IGEL OS 12.10, see [Tested with](#tested-with).

> [!WARNING]
> **Use at your own risk.** igel-mcp is a personal open-source project, not a product of IGEL, Anthropic, OpenAI, Microsoft or Google, and none of them support it. It comes as is, without any warranty, and the author is not liable for any damage, data loss, outage or cost from using it. Read the full [disclaimer](#license-and-disclaimer) before you connect it to a UMS.

## Which setup fits

| Your UMS | Where igel-mcp runs | Start with |
|---|---|---|
| Database on SQL Server or PostgreSQL, UMS on Windows or Linux | On your admin PC, next to your AI app | [Quick start](#quick-start) |
| Embedded database (no external database), UMS on Windows or Linux | On the UMS server, as a service. The AI app on your PC connects over HTTPS | Windows: [Server mode](#server-mode) with the setup wizard. Linux: [Setup (embedded database)](#setup-embedded-database), then [Server mode](#server-mode) by hand |
| Any UMS with a Standard license or higher, no database access wanted | On your admin PC, IMI only | [Quick start](#quick-start), choose "No database, IMI only" |
| Users who are not full UMS administrators | IMI only, each with their own UMS account | Permission-bound mode, see [Safety](#safety) |

The database gives the most detail (effective settings, apps, licenses, logins), the IMI applies the UMS administrator permissions and can check live whether a device is reachable. Both together work best.

## Prerequisites

| What | Needed |
|---|---|
| UMS | IGEL UMS 12. The database tools work with every license. The IMI needs a license at **Standard or higher**, on the Essential tier every IMI request answers 403 |
| UMS database | A read-only login that you create with the scripts in [`sql/`](sql/) or the setup wizard. SQL Server, PostgreSQL or the embedded database. Direct database access is not supported by IGEL, see [Safety](#safety) |
| UMS account | For the IMI: a UMS administrator for igel-mcp with Browse and Read on Devices and Profiles, no global permissions, see [Setup (IMI)](#setup-imi) |
| Network | Direct setup: the PC with igel-mcp reaches the database server and, for the IMI, the UMS web port (usually TCP 8443). Server mode: the admin PCs reach the UMS server on one HTTPS port (8765 by default), nothing else |
| UMS certificate | Nothing to prepare. A certificate from an internal CA or a self-signed one is accepted in the setup wizard |
| PC | Windows 11 or Windows Server 2025, x64, for the installer and the setup wizard. Administrator rights for the installation and for server mode. Linux and macOS: Python 3.10 or later, set up by hand |
| WebView2 | The setup wizard needs the Microsoft Edge WebView2 Runtime. It is part of Windows 11 and Windows Server 2025. On older Windows versions install it from [Microsoft](https://developer.microsoft.com/microsoft-edge/webview2/) |
| AI app | One that can start a local MCP server: Claude Desktop, the ChatGPT desktop app or Codex, GitHub Copilot in VS Code or the Copilot CLI, Gemini CLI. Web-only assistants cannot |

Nothing is installed on the devices. On the UMS server something is installed only in server mode.

## Quick start

For the most common case: a Windows admin PC with an AI app (Claude Desktop, ChatGPT, GitHub Copilot or Gemini CLI), the UMS on SQL Server. Setup takes about ten minutes, no config file to edit.

1. **Install:** download `igel-mcp-<version>-setup.exe` from the [latest release](https://github.com/rmagasi/igel-mcp/releases) and run it. It installs igel-mcp into `C:\Program Files\igel-mcp` (Options changes the folder), nothing else, no restart. Until the installer is signed, Windows shows "Windows protected your PC": More info > Run anyway.
2. **Start the setup wizard:** Launch on the last page of the installer, or later from the Start menu, "Configure igel-mcp". It asks you to confirm the [disclaimer](#license-and-disclaimer) first, then:
   - **Data source:** "Directly from the UMS database and/or the IMI", then Microsoft SQL Server, and the IMI if you want live checks on devices.

     ![Setup wizard, first page: the own-risk notice, the data source and the switches for IMI and login history](docs/img/wizard-data-source.png)

   - **Database:** if the Microsoft ODBC Driver 18 for SQL Server is missing, **Install driver** downloads it from Microsoft, checks it against the pinned version and installs it (Windows asks once for administrator rights). Then the server name as your PC reaches it, database and schema (UMS Administrator > Datasource, see [step 2 of the SQL Server setup](#setup-sql-server)). **Create read-only login** creates `mcp_reader` with a generated password if you have a SQL sysadmin account at hand. Otherwise your DBA runs the script from [step 3 of the SQL Server setup](#setup-sql-server) and gives you the password. **Test connection** checks it, Next needs a passing test.
   - **IMI:** the UMS address with the web port, usually `https://<UMS server>:8443`, and a UMS account with Browse and Read on Devices and Profiles ([Setup (IMI)](#setup-imi), steps 1 and 2). **Check certificate** offers to trust an internal or self-signed UMS certificate, **Test IMI** checks the login.
   - **AI apps:** the apps found on your PC are switched on. Each gets an entry named `igel`, other entries stay, and a backup of every file is made. See [Connect AI apps](#connect-ai-apps).
   - **Finish** writes the settings to `%APPDATA%\igel-mcp\igel-mcp.env` (addresses and names only) and the passwords to the Windows Credential Manager of your account.
3. **Restart the AI app** completely (Claude Desktop: tray icon > Quit, then start it again).
4. **Ask:** "How many devices does the UMS have, and how many are online?"

Run the wizard again at any time to change a setting, it starts from your current values. Prefer to set it up by hand, or igel-mcp runs on Linux? The [setup sections](#setup-sql-server) below show every step.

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

Which files are signed, by whom and what igel-mcp sends where: [Code signing policy](docs/code-signing-policy.md). The licenses of the software inside the Windows package are in `THIRD-PARTY-NOTICES.txt` in the install folder.

setup.exe and the MSI add the install folder to the system `PATH`, so `igel-mcp` works in a new PowerShell window. They upgrade an older version in place.

### Uninstall

Uninstall in Settings > Apps: the program goes, and with it what is useless without it: the Windows service and the firewall rule of server mode, and the `igel` entry in the AI apps of the user who uninstalls (a backup of each config file is kept). Your settings in `%APPDATA%\igel-mcp` and the passwords in the Credential Manager stay for a later reinstall. To remove those too, run `igel-mcp cleanup --data` before uninstalling, on a server `igel-mcp cleanup --data --server` as administrator, which also removes `%ProgramData%\igel-mcp`. Other users of the same PC keep their own entries and data, each runs `igel-mcp cleanup --data` once before the uninstall. The ODBC driver stays too, other software may use it.

## Setup (SQL Server)

The setup wizard does steps 3, 4, 6, 7 and 8 for you ([quick start](#quick-start)). By hand:

1. **Install** igel-mcp ([Install](#install)) and the [Microsoft ODBC Driver 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server) on the machine that runs igel-mcp (`igel-mcp odbc install` does it).
2. **Find the database and schema** of the UMS: UMS Administrator > Datasource, fields **Schema** and **Database / SID**. On the UMS server, `umsadmin-cli db list` shows them too.

   ![UMS Administrator, Datasource: the fields Schema and Database / SID](docs/img/ums-admin-datasource.png)
3. **Write the script** with these names filled in (from the ZIP without `PATH`: `& "C:\Program Files\igel-mcp\igel-mcp.exe" sql ...`):
   ```powershell
   igel-mcp sql mssql --database umsdb --schema rmlogin -o mcp_reader.sql
   ```
   Give every installation of igel-mcp a login of its own with `--login`, for example `--login mcp_reader_pc01`: a new password on one PC then locks out no other, and the SQL Server log shows which installation connected. The setup wizard does that by itself and names the login after the computer (`mcp_reader_<computer name>`). Without `--login` the script uses the name `mcp_reader`.

   Open `mcp_reader.sql` and replace `<choose a password>`. The login is created with `CHECK_POLICY = ON`, so the Windows password policy applies. Avoid `; ' " { } =` in the password, they break connection strings.
4. **Run it as sysadmin**, for example on the database server in PowerShell with `sqlcmd -S localhost -E -C -i mcp_reader.sql` (`-E` signs in with your Windows account, `-C` accepts a self-signed SQL Server certificate), or open it in SQL Server Management Studio. The check at the end lists the locked columns: 59 rows with `DENY` on UMS 12.15.100. Delete the file afterwards, it holds the password.

   The account needs the SQL Server role sysadmin: usually the account chosen during the SQL Server setup, or your DBA. Being a local Windows administrator is not enough, `Login failed for user '...'` means the account is no SQL sysadmin. If no sysadmin is left at all, Microsoft describes the way back in through single-user mode: [Connect to SQL Server when system administrators are locked out](https://learn.microsoft.com/sql/database-engine/configure-windows/connect-to-sql-server-when-system-administrators-are-locked-out).
5. **Make SQL Server reachable** from the machine that runs igel-mcp:
   - TCP/IP enabled in SQL Server Configuration Manager > SQL Server Network Configuration (off by default on Express and Developer), port 1433 unless you changed it
   - the port open in the firewall of the SQL Server for that machine only, for example `New-NetFirewallRule -DisplayName "SQL Server for igel-mcp" -Direction Inbound -Protocol TCP -LocalPort 1433 -RemoteAddress <igel-mcp machine> -Action Allow`
   - if the database must not be reachable over the network, run igel-mcp on the database server instead and connect through [server mode](#server-mode)
6. **Settings:** on the machine that runs igel-mcp (where your AI app runs), create the settings file in PowerShell:
   ```powershell
   New-Item -ItemType Directory -Force "$env:APPDATA\igel-mcp" | Out-Null
   notepad "$env:APPDATA\igel-mcp\igel-mcp.env"
   ```
   Answer "Yes" to create it, and add:
   ```ini
   # Replace every <...> with your own value
   IGEL_MCP_DB_TYPE=mssql
   IGEL_MCP_DB_HOST=<SQL Server name, as this machine reaches it>
   IGEL_MCP_DB_NAME=<UMS database, for example umsdb>
   IGEL_MCP_DB_USER=mcp_reader
   # Only with a self-signed SQL Server certificate (lab, fresh install), remove the #:
   # IGEL_MCP_DB_TRUST_SERVER_CERT=true
   ```
   Then store the password from step 3 in the Windows Credential Manager, not in the file: `igel-mcp secret set IGEL_MCP_DB_PASSWORD` asks for it without showing it.
   - `IGEL_MCP_DB_HOST` is the SQL Server as seen from this machine, not the `localhost` the UMS Administrator shows (that is the UMS server's own view). A named instance is `host\instance`. The port is 1433 unless you set `IGEL_MCP_DB_PORT`.
   - Replace every `<...>`, a value copied from the example ends in "cannot resolve" or "login failed".
   - SQL Server with a self-signed certificate (a lab, a fresh install): remove the `#` before `IGEL_MCP_DB_TRUST_SERVER_CERT=true`, see the note below. Better: a certificate from a CA this machine trusts.
   - In a domain, `IGEL_MCP_DB_AUTH=windows` signs in as the Windows account igel-mcp runs under instead of user and password (create the login `FROM WINDOWS`, see below).
   - On Linux or macOS there is no secret store yet: put `IGEL_MCP_DB_PASSWORD=...` in the file and make it readable for your account only (`chmod 600`).
7. **Test:** `igel-mcp --env-file "$env:APPDATA\igel-mcp\igel-mcp.env" --check` prints the UMS version and the device count. If not, see [Troubleshooting](#troubleshooting), the messages say which setting to check.
8. **AI app:** add the `igel` entry as shown in [Connect AI apps](#connect-ai-apps), then restart the app.

**After every UMS update**, renew the column locks, a UMS update can recreate tables: `igel-mcp sql mssql --database umsdb --schema rmlogin --deny-only -o deny.sql`, then run `deny.sql` the same way. For Windows authentication, create the login with `CREATE LOGIN [DOMAIN\account] FROM WINDOWS` instead and keep the rest of the script.

ODBC Driver 18 encrypts by default (`Encrypt=yes`) and checks the server certificate ([Microsoft](https://learn.microsoft.com/sql/connect/odbc/major-version-differences)). With a self-signed certificate `IGEL_MCP_DB_TRUST_SERVER_CERT=true` skips the check, for a lab only, Microsoft warns against it in production. The UMS database needs compatibility level 130 or higher (SQL Server 2016 and later), igel-mcp uses `OPENJSON` for lists.

## Setup (PostgreSQL)

1. Install igel-mcp ([Install](#install)), with Python `uv tool install git+https://github.com/rmagasi/igel-mcp`
2. Create a read-only role in the UMS database (example for schema `rmlogin`, run as the database owner or a superuser):
   ```sql
   CREATE ROLE mcp_reader LOGIN PASSWORD '...';
   GRANT CONNECT ON DATABASE <umsdb> TO mcp_reader;
   GRANT USAGE ON SCHEMA rmlogin TO mcp_reader;
   GRANT SELECT ON ALL TABLES IN SCHEMA rmlogin TO mcp_reader;
   ALTER DEFAULT PRIVILEGES FOR ROLE <ums owner> IN SCHEMA rmlogin GRANT SELECT ON TABLES TO mcp_reader;
   ALTER ROLE mcp_reader SET default_transaction_read_only = on;
   ```
   Then lock the secret columns, and again after every UMS update: `igel-mcp sql postgres --schema rmlogin -o mcp_reader_lock.sql` writes the script, run it with `psql -d <umsdb> -v ON_ERROR_STOP=1 -f mcp_reader_lock.sql`.
3. Allow the role in `pg_hba.conf` from the machine that runs igel-mcp only. The file is in the PostgreSQL data directory (`SHOW hba_file;` shows the path, on Windows and Linux). If PostgreSQL listens on localhost only (`listen_addresses`), either add the server's address there or run igel-mcp on the database server in [server mode](#server-mode).
4. Settings: as in [step 6 of the SQL Server setup](#setup-sql-server), with `IGEL_MCP_DB_TYPE=postgres` (the default) and the PostgreSQL host, database and schema, or let the setup wizard write them. Then `igel-mcp --env-file <file> --check`.

## Setup (embedded database)

The embedded UMS database (Apache Derby) listens on `localhost:1528` of the UMS server only, so igel-mcp runs on that server. MCP clients on other machines reach it through [server mode](#server-mode).

1. Install igel-mcp on the UMS server: the [Windows ZIP or MSI](#install), or with Python `uv tool install "igel-mcp[derby] @ git+https://github.com/rmagasi/igel-mcp"`
2. Create a read-only Derby user. `igel-mcp sql derby -o derby_mcp_reader.sql` writes the script, set the password in it, then run it once in Derby's `ij` tool as the UMS database user `rmlogin`. Java and the Derby tools ship with the UMS (the jar version follows the UMS release):
   ```powershell
   $rm  = "C:\Program Files\IGEL\RemoteManager"
   $lib = "$rm\rmguiserver\lib"
   & "$rm\_jvm\bin\java.exe" -cp "$lib\derbyclient-10.17.1.0.jar;$lib\derbytools-10.17.1.0.jar;$lib\derbyshared-10.17.1.0.jar" org.apache.derby.tools.ij
   ```
   ```sql
   CONNECT 'jdbc:derby://localhost:1528/rmdb;user=rmlogin;password=...';
   RUN 'C:\path\to\derby_mcp_reader.sql';
   ```
   On Linux, as root (tested on Ubuntu 24.04):
   ```bash
   rm=/opt/IGEL/RemoteManager
   lib=$rm/rmguiserver/lib
   "$rm/_jvm/bin/java" -cp "$lib/derbyclient-10.17.1.0.jar:$lib/derbytools-10.17.1.0.jar:$lib/derbyshared-10.17.1.0.jar" org.apache.derby.tools.ij
   ```
   The `CONNECT` and `RUN` lines are the same, with a Linux path to the script. The change applies to new connections at once, no UMS restart needed.
3. Set `IGEL_MCP_DB_TYPE=derby` and `IGEL_MCP_DB_USER=mcp_reader`, and put the password in an env file only Administrators (Linux: root and the run account) can read (`IGEL_MCP_ENV_FILE`). Host, port, database name, Java and the Derby driver are found automatically under the UMS installation (`C:\Program Files\IGEL\RemoteManager` or `/opt/IGEL/RemoteManager`). On Linux igel-mcp installs with Python, there is no package.
4. Test: `igel-mcp --check`

## Setup (IMI)

The IGEL Management Interface (IMI) is the REST API of the UMS server. igel-mcp only reads through it (GET plus login and logout), and the UMS applies the permissions of the account it signs in with. The IMI needs a UMS license at Standard or higher.

1. **Create a UMS administrator for igel-mcp:** in the UMS Web App under User Management > Users > Create, or in the UMS Console under System > Administrator accounts > New. A local user, for example `mcp-readonly`, with a long password of its own. Leave all global permissions unset, igel-mcp needs none of them ([IGEL: administrator accounts](https://kb.igel.com/en/how-to-start-with-igel/current/igel-ums-12-basic-configuration)).
2. **Give it read access** to what it should see. In the UMS Console, right-click the **Devices** node > Access Control > Add the user > allow **Browse** and **Read**. Do the same on the **Profiles** node. Rights on a node apply to everything below it, so for a part of the fleet only, set them on that directory instead ([IGEL: access control](https://kb.igel.com/en/universal-management-suite/12.06.100/assigning-permissions)). Objects without Read answer "not found" or 403 over the IMI. Browse and Read on Devices and Profiles is enough for every IMI tool, the firmware list included (tested on UMS 12.15.100). If you use priority profiles, give Read on the **Priority Profiles** node too.
3. **Find the IMI address:** the UMS server name from the web certificate, with the web port, usually 8443, for example `https://ums01.example.local:8443`. Open it in a browser on the igel-mcp machine: if the browser shows no certificate warning, step 4 is not needed.
4. **Trust the web certificate** if it comes from an internal CA or is self-signed. The setup wizard does it with **Check certificate**. By hand: export the root certificate as PEM (in the browser: certificate > certification path > root > Base-64 export), save it next to the settings file as `%APPDATA%\igel-mcp\ums-web-ca.pem`, and point `IGEL_MCP_IMI_CA_FILE` to it.
5. **Settings:** the setup wizard writes them on its IMI page. By hand, open the settings file from the database setup, `notepad "$env:APPDATA\igel-mcp\igel-mcp.env"`, and add these lines below the database settings. If you use the IMI only, create the file as in [step 6 of the SQL Server setup](#setup-sql-server) with just these lines:
   ```ini
   # Replace every <...> with your own value
   IGEL_MCP_IMI_URL=https://<UMS server>:8443
   IGEL_MCP_IMI_USER=mcp-readonly
   # Only with a certificate from an internal CA or a self-signed one, remove the #:
   # IGEL_MCP_IMI_CA_FILE=C:\Users\<you>\AppData\Roaming\igel-mcp\ums-web-ca.pem
   ```
   and store the password from step 1: `igel-mcp secret set IGEL_MCP_IMI_PASSWORD`.
6. **Test:** `igel-mcp --env-file "$env:APPDATA\igel-mcp\igel-mcp.env" --check` now also prints `IMI at ... answers, logged in as mcp-readonly` with the device and firmware counts.
7. **Check in your AI app:** igel-mcp reads the settings only when it starts, so restart the app completely (Claude Desktop: tray icon > Quit). Then ask in a new chat "Is <device name> reachable right now?". The answer comes from `imi_device_online`, the UMS contacts the device live, so it shows that the IMI works from the app too.

For people who are not full UMS administrators, use [permission-bound mode](#safety) instead: no shared account, everyone signs in with their own UMS account.

## Connect AI apps

The setup wizard adds igel-mcp to these apps on its AI apps page, with a backup of each file. For an [igel-mcp server](#server-mode), the entry gets `connect` as the last argument. By hand, add the entry below to the app's file, keep the other entries, and restart the app. The paths are the defaults of setup.exe and the wizard, adjust them to yours (a Python install: `(Get-Command igel-mcp).Source` shows the program).

| App | File | Works in |
|---|---|---|
| Claude Desktop | Depends on the version and how it was installed. Current MSIX installs (claude.ai, Store, WinGet): `%LOCALAPPDATA%\Claude-Data\claude_<id>\claude_desktop_config.json`. Older MSIX installs: `%LOCALAPPDATA%\Packages\Claude_<id>\LocalCache\Roaming\Claude\claude_desktop_config.json`. Classic installs: `%APPDATA%\Claude\claude_desktop_config.json`. The wizard writes the entry into every one of these whose folder exists. "Edit Config" in Claude may open the wrong file ([issue](https://github.com/anthropics/claude-code/issues/26073)) | Claude Desktop |
| ChatGPT | `%USERPROFILE%\.codex\config.toml` | ChatGPT desktop app, Codex CLI and the Codex IDE extension, they share this file ([OpenAI](https://developers.openai.com/codex/mcp)) |
| GitHub Copilot | `%USERPROFILE%\.copilot\mcp-config.json` | Copilot CLI and VS Code agent mode ([GitHub](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers), [VS Code](https://code.visualstudio.com/docs/agent-customization/mcp-servers)) |
| Gemini CLI | `%USERPROFILE%\.gemini\settings.json` | Gemini CLI ([Google](https://www.geminicli.com/docs/tools/mcp-server)), not the Gemini web or phone app |

Claude Desktop and Gemini CLI, under `mcpServers` (with other servers in the file, add only the `"igel": { ... }` block, with a comma between the entries):

```json
{
  "mcpServers": {
    "igel": {
      "command": "C:\\Program Files\\igel-mcp\\igel-mcp.exe",
      "args": ["--env-file", "C:\\Users\\<you>\\AppData\\Roaming\\igel-mcp\\igel-mcp.env"]
    }
  }
}
```

GitHub Copilot, the same under `mcpServers` with two more fields:

```json
"igel": {
  "type": "local",
  "command": "C:\\Program Files\\igel-mcp\\igel-mcp.exe",
  "args": ["--env-file", "C:\\Users\\<you>\\AppData\\Roaming\\igel-mcp\\igel-mcp.env"],
  "tools": ["*"]
}
```

ChatGPT, a table in the TOML file. Use single quotes: in double quotes a single backslash (`C:\Users`) is invalid TOML and the ChatGPT app stops at its loading screen.

```toml
[mcp_servers.igel]
command = 'C:\Program Files\igel-mcp\igel-mcp.exe'
args = ['--env-file', 'C:\Users\<you>\AppData\Roaming\igel-mcp\igel-mcp.env']
```

The Copilot app in Windows and Microsoft 365 Copilot cannot start a local MCP server, they are not supported.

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
6. On the workstation: a settings file with `IGEL_MCP_CONNECT_URL=https://<server>:8765/mcp` and, for a private CA, `IGEL_MCP_CONNECT_CA_FILE`, the token in the Credential Manager with `igel-mcp secret set IGEL_MCP_CONNECT_TOKEN` (Linux and macOS: `IGEL_MCP_CONNECT_TOKEN` in the file, `chmod 600`). The AI app entry is the one from [Connect AI apps](#connect-ai-apps) with `connect` after the settings file:

   ```json
   "igel": {
     "command": "C:\\Program Files\\igel-mcp\\igel-mcp.exe",
     "args": ["--env-file", "C:\\Users\\<you>\\AppData\\Roaming\\igel-mcp\\igel-mcp.env", "connect"]
   }
   ```

Every request without a valid token gets a 401 before it reaches MCP. The Host header must be one of `IGEL_MCP_HTTP_NAMES`. The log has one line per call (client, tool, outcome, duration) and never the arguments or results.

## Troubleshooting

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
| The AI app shows no igel tools | Run the command from its entry with `--check` in PowerShell, then restart the app completely (Claude Desktop: tray icon > Quit). ChatGPT stuck on its loading screen: a broken `config.toml`, see [Connect AI apps](#connect-ai-apps) |

## Configuration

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

**Code signing policy:** see [docs/code-signing-policy.md](docs/code-signing-policy.md). Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by [SignPath Foundation](https://signpath.org), once the application is accepted. Until then the Windows files are unsigned.

**Use at your own risk.** igel-mcp is a personal open-source project, built and tested in a lab in the author's own time. It is not a product of IGEL Technology, Anthropic, OpenAI, Microsoft or Google, and none of them support it.

- This content is without any warranty or support by IGEL Technology.
- THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
- Test in non-production environment and have backups and a plan to restore from backup.

The license terms that apply are sections 7 and 8 of the Apache License 2.0.

igel-mcp only reads, but it connects to your UMS database and IMI with the accounts you give it, and the AI app you connect sends what igel-mcp reads to that app's provider. Try it in a lab first, check what your AI provider does with the data, and follow your organisation's rules before you point it at a production UMS. The installer and the setup wizard ask you to confirm this.

Not affiliated with or endorsed by IGEL Technology GmbH. IGEL is a trademark of IGEL Technology GmbH. Claude, ChatGPT, GitHub Copilot and Gemini are trademarks of their owners.
