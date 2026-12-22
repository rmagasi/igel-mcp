# Server mode

For a UMS whose database is only reachable on the UMS server (the embedded database, or a database firewalled to the UMS), igel-mcp runs there and MCP clients connect over HTTPS. Opt-in, it adds a listening port on the UMS server.

## With the setup wizard (Windows)

On the UMS server:

1. Run `igel-mcp-<version>-setup.exe` there and start the wizard (Launch, or "Configure igel-mcp" in the Start menu). It sees the UMS and asks who uses igel-mcp: choose **AI apps on other PCs**, then **Next (as administrator)** (the service, `%ProgramData%\igel-mcp` and the firewall rule need it).

   ![Setup wizard on the UMS server: server mode chosen](img/wizard-server-role.png)

2. **Database:** the values come from the UMS itself (`umsadmin-cli db show` of the active data source). For the embedded database, **Create read-only user** connects once as `rmlogin` and creates `mcp_reader` with read-only access, the `rmlogin` password is not stored. For SQL Server, **Create read-only login** works as in the [quick start](get-started.md#quick-start). The IMI is optional, as on a PC.

   ![Setup wizard, database page with the values taken from the UMS](img/wizard-server-database.png)

3. **Certificate:** a PFX file from your CA, or a self-signed certificate for a lab (the clients then get its public part with their client file). **Address for clients** is the name the admin PCs use, it must be in the certificate.
4. **Clients:** one per admin PC or person. Each gets a token and a **client file** (`<name>.igelmcp`) with the address, the token and, for a self-signed certificate, its public part. The token in the file is encrypted (scrypt, AES-256-GCM) with a **passphrase** that the wizard makes and shows once when you save the file. Copy the file to the admin PC and give the admin the passphrase on another way, for example by phone or chat, never in the same mail. **Own UMS account** makes the client permission-bound (IMI only, under that person's UMS account). The server keeps only a hash of each token, **Remove** locks a client out.

   ![Setup wizard, clients page: one client and the fields for a new one](img/wizard-server-clients.png)

5. **Port and firewall:** port 8765 unless you choose another, and the addresses of the admin PCs. The wizard creates the firewall rule "igel-mcp server mode" for these addresses only, never for everyone.

   ![Setup wizard, port and firewall page](img/wizard-server-network.png)

6. **Finish** writes `%ProgramData%\igel-mcp\config\server.env`, puts the passwords in the encrypted machine store, installs or restarts the service `igel-mcp` and tests it with a temporary token, which is removed afterwards.

Run the wizard again as administrator to add or remove clients, or to change the certificate or the port.

On each admin PC: run setup.exe, then double-click the client file. The wizard opens with the file loaded: tick the risk box, **Next**, enter the **passphrase**, **Import**, then **Test connection**. Finish puts the token (and for a permission-bound client your UMS password) in the Credential Manager, deletes the client file and adds `igel-mcp --env-file <settings file> connect` to the AI apps you pick.

| First page | Client file read | AI apps |
|---|---|---|
| ![Setup wizard on an admin PC: data from an igel-mcp server](img/wizard-client-data-source.png) | ![Setup wizard, the client file is read and the server address filled in](img/wizard-client-file.png) | ![Setup wizard, AI apps page](img/wizard-ai-apps.png) |

Without the wizard window, for scripts and software deployment:

```powershell
# as the user who will use igel-mcp, not as SYSTEM. Asks for the passphrase without showing it.
igel-mcp client import C:\path\pc1.igelmcp --accept-risk --apps claude
```

The command tests the connection, stores the token in the Credential Manager of that user, writes the settings, registers igel-mcp in the AI apps and deletes the file. Exit code 0 means done, 1 means nothing was changed. In a terminal the command asks for the passphrase. For an unattended run it is read from `IGEL_MCP_CLIENT_PASSPHRASE` or from stdin with `--passphrase-stdin`. It is never an argument, because arguments show up in process lists and deployment logs. Each client has its own token, so a rollout needs one file and passphrase per PC or person.

`igel-mcp-setup.exe ClientFile="C:\path\pc1.igelmcp"` starts the wizard at the end of the installation with that file loaded. Without the parameter everything works as before.

## By hand (Windows and Linux)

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
6. On the workstation: a settings file with `IGEL_MCP_CONNECT_URL=https://<server>:8765/mcp` and, for a private CA, `IGEL_MCP_CONNECT_CA_FILE`, the token in the Credential Manager with `igel-mcp secret set IGEL_MCP_CONNECT_TOKEN` (Linux and macOS: `IGEL_MCP_CONNECT_TOKEN` in the file, `chmod 600`). The AI app entry is the one from [Connect AI apps](ai-apps.md) with `connect` after the settings file:

   ```json
   "igel": {
     "command": "C:\\Program Files\\igel-mcp\\igel-mcp.exe",
     "args": ["--env-file", "C:\\Users\\<you>\\AppData\\Roaming\\igel-mcp\\igel-mcp.env", "connect"]
   }
   ```

Every request without a valid token gets a 401 before it reaches MCP. The Host header must be one of `IGEL_MCP_HTTP_NAMES`. The log has one line per call (client, tool, outcome, duration) and never the arguments or results.

---

Back to the [README](../README.md).
