# Install

- **Windows, setup.exe** (recommended): `igel-mcp-<version>-setup.exe` from the GitHub release installs igel-mcp and the setup wizard, see the [quick start](get-started.md#quick-start). No Python needed. The Microsoft ODBC Driver 18 for SQL Server is only needed for a UMS database on SQL Server: the wizard installs it when you choose SQL Server, or run `igel-mcp odbc install` (both download the pinned version from Microsoft, check it and accept Microsoft's license terms on your behalf, see [docs/install-terms.md](install-terms.md)). `igel-mcp odbc status` shows whether it is there.
- **Windows, MSI** for software deployment (Intune, Configuration Manager): `igel-mcp-<version>-x64.msi`, per machine. Install the [Microsoft ODBC Driver 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server) first for SQL Server. Silent: `msiexec /i igel-mcp-<version>-x64.msi /qn` (optionally `INSTALLFOLDER="D:\Tools\igel-mcp"`), setup.exe takes `/quiet InstallFolder="..."`. Each user then runs "Configure igel-mcp" once, settings and passwords are per user.
- **Windows, ZIP** (no installation): unpack `igel-mcp-<version>-windows-x64.zip`, for example into `C:\Program Files`, it holds the folder `igel-mcp` with `igel-mcp.exe` and `igel-mcp-configure.exe`. Install the ODBC driver yourself.
- **With Python 3.10 or later** (Linux, macOS, Windows): `uv tool install "igel-mcp[mssql]"`, with the extras you need: `mssql` for SQL Server, `derby` for the embedded database. PostgreSQL needs no extra. uv puts the program in its tool folder (`uv tool dir --bin` shows it, on Windows usually `%USERPROFILE%\.local\bin\igel-mcp.exe`). On Windows `igel-mcp-configure` starts the setup wizard. See [uv](https://docs.astral.sh/uv/).

The Windows files are signed from version 0.1.4: Windows shows the publisher "Open Source Developer Robert Daniel Magasi". How to check a download, and what igel-mcp sends where: [Code signing policy](code-signing-policy.md). The licenses of the software inside the Windows package are in `THIRD-PARTY-NOTICES.txt` in the install folder.

setup.exe and the MSI add the install folder to the system `PATH`, so `igel-mcp` works in a new PowerShell window. They upgrade an older version in place.

> [!NOTE]
> During an update, setup looks for a running igel-mcp, an AI app keeps it open in the background. If it finds one, it asks: quit your AI apps and choose Retry, or choose Ignore and setup ends igel-mcp itself. A silent install does not ask and ends it. Before the question, Windows checks which files are in use. On some PCs this takes a few minutes with only the progress bar. In server mode setup stops the service and starts it again. Restart your AI apps afterwards, so they find igel-mcp again (Claude Desktop: quit it from the tray icon, then start it). On a server, run the MSI from an elevated prompt or use setup.exe. Versions 0.1.0 and 0.1.1 did not do this: if igel-mcp no longer starts after an update with one of them, see [Troubleshooting](troubleshooting.md#igel-mcp-no-longer-starts-after-an-update).

## Uninstall

Uninstall in Settings > Apps: the program goes, and with it what is useless without it: the Windows service and the firewall rule of server mode, and the `igel` entry in the AI apps of the user who uninstalls (a backup of each config file is kept). Your settings in `%APPDATA%\igel-mcp` and the passwords in the Credential Manager stay for a later reinstall. To remove those too, run `igel-mcp cleanup --data` before uninstalling, on a server `igel-mcp cleanup --data --server` as administrator, which also removes `%ProgramData%\igel-mcp`. Other users of the same PC keep their own entries and data, each runs `igel-mcp cleanup --data` once before the uninstall. The ODBC driver stays too, other software may use it.

---

Back to the [README](../README.md).
