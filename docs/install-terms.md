# License terms of igel-mcp and its setup

**igel-mcp** is under the [Apache License 2.0](../LICENSE). By installing it you accept these terms.

**Use at your own risk.** igel-mcp is a personal open-source project, not a product of IGEL Technology, Anthropic, OpenAI, Microsoft or Google, and none of them support it. It is provided "as is", without warranty of any kind, and the author is not liable for any damage, data loss, outage or cost that comes from using it (Apache License 2.0, sections 7 and 8). igel-mcp only reads, but the AI app you connect sends what it reads from your UMS to that app's provider. Try it in a lab first and follow your organisation's rules.

**Microsoft ODBC Driver 18 for SQL Server.** igel-mcp needs this driver only to read a UMS database on SQL Server, and setup.exe does not install it. When you choose SQL Server in the setup wizard and the driver is missing, **Install driver** (or the command `igel-mcp odbc install`) downloads it from Microsoft (download.microsoft.com), checks it against the pinned version (whose Microsoft signature the igel-mcp build verifies) and installs it. The driver is not part of igel-mcp and is not shipped with it. It is installed with Microsoft's license accepted on your behalf (`IACCEPTMSODBCSQLLICENSETERMS=YES`), so by installing it this way you accept the Microsoft Software License Terms for Microsoft ODBC Driver 18 for SQL Server, see [Download ODBC Driver for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server). If you don't want that, install the driver yourself from that page, the wizard then skips this step.

Uninstalling igel-mcp leaves the driver in place, other software may use it. It can be removed in Settings > Apps.

**Third-party software.** The package contains open-source software under its own licenses, listed with the license texts in `THIRD-PARTY-NOTICES.txt` in the install folder.

**Uninstalling.** Settings > Apps removes the program, and with it the Windows service and firewall rule of server mode and the igel entry in the AI apps of the user who uninstalls. Your settings and the stored passwords stay, `igel-mcp cleanup --data` removes them, see the README.

The setup program is built with the [WiX Toolset](https://wixtoolset.org/) (MS-RL).
