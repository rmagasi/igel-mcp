# <img src="assets/brand/igel-mcp-256.png" width="40" alt="" align="top"> igel-mcp

**Website:** [igel-mcp.com](https://igel-mcp.com)

**Author and maintainer:** Robert Magasi ([GitHub](https://github.com/rmagasi), [robertmagasi.com](https://robertmagasi.com))

<!-- mcp-name: io.github.rmagasi/igel-mcp -->

An MCP server that lets AI assistants (Claude, ChatGPT, GitHub Copilot, Gemini CLI and other MCP clients) answer questions about an IGEL UMS and its IGEL OS 12 devices: which devices are online, which setting really applies on a device and why, which licenses expire, how the UMS is structured. Read-only by design, it cannot change the UMS or a device.

It reads the UMS database (PostgreSQL, SQL Server or the embedded database) and the IGEL Management Interface (IMI), tested against UMS 12.15.100.

> **Status:** first release, a preview, not production ready. Tested in a lab against UMS 12.15.100 with IGEL OS 12.10, see [Tested with](docs/tested-with.md), not yet against a large real fleet. Expect issues, and please [report them](https://github.com/rmagasi/igel-mcp/issues) so they get fixed.

> [!IMPORTANT]
> **Use version 0.1.2 or later.** The setup wizard of 0.1.0 could stop the workspace of Claude Desktop (Cowork, code execution) from starting. The setup of 0.1.0 and 0.1.1 could leave a broken install when it updated while an AI app was open. Both are fixed, repair steps for an affected PC: [Troubleshooting](docs/troubleshooting.md).

> [!WARNING]
> **Use at your own risk.** igel-mcp is a personal open-source project, not a product of IGEL, Anthropic, OpenAI, Microsoft or Google, and none of them support it. It comes as is, without any warranty, and the author is not liable for any damage, data loss, outage or cost from using it. Read the full [disclaimer](#license-and-disclaimer) before you connect it to a UMS.

## Quick start

1. **Decide where igel-mcp runs:** on your admin PC next to the AI app, or on the UMS server in server mode. [Which setup fits](docs/get-started.md#which-setup-fits) tells you which one you need.
2. **Install:** download `igel-mcp-<version>-setup.exe` from the [releases page](https://github.com/rmagasi/igel-mcp/releases) and run it. The installer is not signed yet, see [Install](docs/install.md).
3. **Run the setup wizard:** "Configure igel-mcp" in the Start menu. It asks for the data source, tests the connection and connects your AI apps. Every step is in [Get started](docs/get-started.md#quick-start).
4. **Restart the AI app and ask:** "How many devices does the UMS have, and how many are online?"

Linux and macOS, or without the wizard: [Setup by hand](docs/setup-by-hand.md).

## Documentation

The documentation is on [igel-mcp.com/docs](https://igel-mcp.com/docs/) and in [`docs/`](docs/), the same pages. The Windows package carries them too.

| Topic | What is in it |
|---|---|
| <a name="which-setup-fits"></a><a name="prerequisites"></a>[Get started](docs/get-started.md) | Which setup fits, the prerequisites, the quick start with the setup wizard |
| <a name="install"></a><a name="uninstall"></a>[Install](docs/install.md) | setup.exe, MSI, ZIP, with Python, and how to uninstall |
| <a name="server-mode"></a>[Server mode](docs/server-mode.md) | igel-mcp on the UMS server, with the setup wizard and by hand |
| <a name="tools"></a><a name="example-questions"></a><a name="skill"></a>[Tools and example questions](docs/tools.md) | What you can ask, every tool, the skill for Claude |
| <a name="safety"></a><a name="what-leaves-your-network"></a>[Safety and your data](docs/safety.md) | How read-only is enforced, and what the AI app sends to its provider |
| [Setup by hand](docs/setup-by-hand.md) | Every step without the wizard: SQL Server, PostgreSQL, the embedded database, the IMI, Linux |
| [Connect AI apps](docs/ai-apps.md) | The entry for Claude Desktop, ChatGPT, GitHub Copilot and Gemini CLI, and where each app keeps its file |
| [Configuration](docs/configuration.md) | Every setting of the env file |
| [Troubleshooting](docs/troubleshooting.md) | Messages you may see and what to do |
| [Code signing policy](docs/code-signing-policy.md) | The Windows files are not signed yet: how to check a download, how signing will work, and the privacy statement |
| <a name="tested-with"></a>[Tested with](docs/tested-with.md) | The versions igel-mcp was tested with, and what was not tested |
| [UMS database schema map](docs/schema-map-ums-12.15.100.md) | The UMS tables the database tools read |
| [Install terms](docs/install-terms.md) | What the installer and the setup wizard download and accept on your behalf |
| [Changelog](CHANGELOG.md) | What changed in each version |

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
