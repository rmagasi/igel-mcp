# Safety and your data

## Safety

- **Read-only three times:** a database role with SELECT only, read-only sessions, and a SQL check that lets exactly one SELECT through (no writes, no second statement, no server functions).
- **Secrets stay out:** keys, passwords, tokens and license keys are locked at column level in the database ([sql/mcp_reader_column_lock.sql](../sql/mcp_reader_column_lock.sql)). Encrypted settings such as Wi-Fi keys are masked in every result.
- **Embedded database:** Derby cannot lock single columns. igel-mcp refuses every query that touches a secret column there (also behind an alias or a function). On a table with secret columns it also refuses `SELECT *` and column lists on a table alias, the two ways to read a column without naming it, marks those columns unreadable and masks them in sample rows. Writes are refused by the read-only Derby user itself.
- **Other UMS versions:** the list of secret columns and the column lock scripts come from the tested UMS schema version. igel-mcp also carries the list of all tables and columns of that version, and `db_query`, `db_sample_rows` and `db_describe_table` read only what is on it: a table or column a UMS update adds is refused, or hidden behind a `SELECT *`, until igel-mcp was updated. Known data keeps working. On any other version than the tested one the database tools also say so in every answer. `IGEL_MCP_SCHEMA_CHECK=strict` makes them refuse until igel-mcp is updated. `igel-mcp --check` shows it too
- **SQL Server:** has no read-only session setting, so read-only comes from permissions: `db_datareader` plus `DENY SELECT` on the secret columns ([sql/mssql_mcp_reader.sql](../sql/mssql_mcp_reader.sql)). igel-mcp also connects with `ApplicationIntent=ReadOnly` and rolls back every statement.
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

Not sent: passwords, keys and encrypted settings (locked or masked), and nothing at all unless the AI app calls a tool. No telemetry, no update checks. The setup wizard contacts Microsoft once if you let it download the ODBC driver, see [docs/install-terms.md](install-terms.md).

---

Back to the [README](../README.md).
