# Code signing policy

Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by [SignPath Foundation](https://signpath.org).

Status: application sent to SignPath Foundation on 2026-12-15, waiting for their answer. Until it is accepted the Windows files are unsigned.

## What is signed

Only the Windows release files that the GitHub Actions workflow `windows-package.yml` builds from this repository: `igel-mcp.exe`, `igel-mcp-configure.exe`, `igel-mcp-<version>-x64.msi` and `igel-mcp-<version>-setup.exe`. Every signing request is approved by hand. Files built anywhere else are never signed.

## Team and roles

| Role | Members |
|---|---|
| Committers and reviewers | [Robert Magasi](https://github.com/rmagasi) |
| Approvers | [Robert Magasi](https://github.com/rmagasi) |

Changes from anyone else come as pull requests and are reviewed before they are merged, see [CONTRIBUTING.md](../CONTRIBUTING.md). All members use multi-factor authentication for GitHub and SignPath.

## Privacy

igel-mcp sends no information to other networked systems unless the user asks for it:

- It connects only to the UMS database, the UMS IMI or the igel-mcp server that the user configures.
- What it reads goes to the AI app the user connects it to. That app may pass it to its AI provider, under that provider's privacy policy.
- The setup wizard downloads the Microsoft ODBC Driver 18 from Microsoft only when the user clicks Install driver ([Microsoft privacy statement](https://privacy.microsoft.com/privacystatement)).
- No telemetry, no update checks.
