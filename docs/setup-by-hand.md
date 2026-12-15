# Setup by hand

Every step the setup wizard does, for those who prefer to do it themselves or run igel-mcp on Linux. On Windows the [quick start](../README.md#quick-start) with the wizard is faster. Back to the [README](../README.md).

## Setup (SQL Server)

The setup wizard does steps 3, 4, 6, 7 and 8 for you ([quick start](../README.md#quick-start)). By hand:

1. **Install** igel-mcp ([Install](../README.md#install)) and the [Microsoft ODBC Driver 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server) on the machine that runs igel-mcp (`igel-mcp odbc install` does it).
2. **Find the database and schema** of the UMS: UMS Administrator > Datasource, fields **Schema** and **Database / SID**. On the UMS server, `umsadmin-cli db list` shows them too.

   ![UMS Administrator, Datasource: the fields Schema and Database / SID](img/ums-admin-datasource.png)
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
   - if the database must not be reachable over the network, run igel-mcp on the database server instead and connect through [server mode](../README.md#server-mode)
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
7. **Test:** `igel-mcp --env-file "$env:APPDATA\igel-mcp\igel-mcp.env" --check` prints the UMS version and the device count. If not, see [Troubleshooting](troubleshooting.md), the messages say which setting to check.
8. **AI app:** add the `igel` entry as shown in [Connect AI apps](ai-apps.md), then restart the app.

**After every UMS update**, renew the column locks, a UMS update can recreate tables: `igel-mcp sql mssql --database umsdb --schema rmlogin --deny-only -o deny.sql`, then run `deny.sql` the same way. For Windows authentication, create the login with `CREATE LOGIN [DOMAIN\account] FROM WINDOWS` instead and keep the rest of the script.

ODBC Driver 18 encrypts by default (`Encrypt=yes`) and checks the server certificate ([Microsoft](https://learn.microsoft.com/sql/connect/odbc/major-version-differences)). With a self-signed certificate `IGEL_MCP_DB_TRUST_SERVER_CERT=true` skips the check, for a lab only, Microsoft warns against it in production. The UMS database needs compatibility level 130 or higher (SQL Server 2016 and later), igel-mcp uses `OPENJSON` for lists.

## Setup (PostgreSQL)

1. Install igel-mcp ([Install](../README.md#install)), with Python `uv tool install git+https://github.com/rmagasi/igel-mcp`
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
3. Allow the role in `pg_hba.conf` from the machine that runs igel-mcp only. The file is in the PostgreSQL data directory (`SHOW hba_file;` shows the path, on Windows and Linux). If PostgreSQL listens on localhost only (`listen_addresses`), either add the server's address there or run igel-mcp on the database server in [server mode](../README.md#server-mode).
4. Settings: as in [step 6 of the SQL Server setup](#setup-sql-server), with `IGEL_MCP_DB_TYPE=postgres` (the default) and the PostgreSQL host, database and schema, or let the setup wizard write them. Then `igel-mcp --env-file <file> --check`.

## Setup (embedded database)

The embedded UMS database (Apache Derby) listens on `localhost:1528` of the UMS server only, so igel-mcp runs on that server. MCP clients on other machines reach it through [server mode](../README.md#server-mode).

1. Install igel-mcp on the UMS server: the [Windows ZIP or MSI](../README.md#install), or with Python `uv tool install "igel-mcp[derby] @ git+https://github.com/rmagasi/igel-mcp"`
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

For people who are not full UMS administrators, use [permission-bound mode](../README.md#safety) instead: no shared account, everyone signs in with their own UMS account.
