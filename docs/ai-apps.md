# Connect AI apps

The setup wizard adds igel-mcp to these apps on its AI apps page, with a backup of each file. For an [igel-mcp server](../README.md#server-mode), the entry gets `connect` as the last argument. By hand, add the entry below to the app's file, keep the other entries, and restart the app. The paths are the defaults of setup.exe and the wizard, adjust them to yours (a Python install: `(Get-Command igel-mcp).Source` shows the program).

| App | File | Works in |
|---|---|---|
| Claude Desktop | `claude_desktop_config.json`, the folder depends on the install, see below | Claude Desktop |
| ChatGPT | `%USERPROFILE%\.codex\config.toml` | ChatGPT desktop app, Codex CLI and the Codex IDE extension, they share this file ([OpenAI](https://developers.openai.com/codex/mcp)) |
| GitHub Copilot | `%USERPROFILE%\.copilot\mcp-config.json` | Copilot CLI and VS Code agent mode ([GitHub](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers), [VS Code](https://code.visualstudio.com/docs/agent-customization/mcp-servers)) |
| Gemini CLI | `%USERPROFILE%\.gemini\settings.json` | Gemini CLI ([Google](https://www.geminicli.com/docs/tools/mcp-server)), not the Gemini web or phone app |

Where Claude Desktop keeps `claude_desktop_config.json`:

- Current MSIX installs (claude.ai, Store, WinGet): `%LOCALAPPDATA%\Claude-Data\claude_<id>\`
- Older MSIX installs: `%LOCALAPPDATA%\Packages\Claude_<id>\LocalCache\Roaming\Claude\`
- Classic installs: `%APPDATA%\Claude\`

The wizard writes the entry into every one of these whose folder exists. "Edit Config" in Claude may open the wrong file ([issue](https://github.com/anthropics/claude-code/issues/26073)).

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

Back to the [README](../README.md).
