# Code signing policy

Status: from version 0.1.4 the Windows files are **signed**. Windows shows the publisher "Open Source Developer Robert Daniel Magasi". Versions up to 0.1.3 are not signed.

The certificate is new. Until Microsoft Defender SmartScreen knows it, Windows may still warn, in two places:

- **In Edge after the download:** "isn't commonly downloaded". Click the arrow next to Delete, then Keep anyway.
- **When you start the file:** "Windows protected your PC". Click More info, then Run anyway.

In both, the publisher shown must be "Open Source Developer Robert Daniel Magasi". If another name stands there, or none, do not run the file.

## The certificate

- An "Open Source Code Signing" certificate of [Certum](https://www.certum.eu) (Asseco Data Systems S.A.), issued to Robert Magasi as a person after an identity check. Certum puts "Open Source Developer" in front of the name.
- Subject: `CN=Open Source Developer Robert Daniel Magasi, O=Open Source Developer, L=Wetzikon, S=Zürich, C=CH`
- SHA-1 thumbprint: `8B8B92B6DF01F8398B7324964E3114328777BD1B`, valid until 24 December 2027. A renewed certificate has a new thumbprint, this page then names it.
- The private key is kept in Certum's cloud service and cannot be exported. It is not in this repository and not on a build machine.
- Certum issues this certificate for open-source software only. igel-mcp is free and under the Apache License 2.0.

## What is signed

Only the Windows release files that the GitHub Actions workflow `windows-package.yml` builds from this repository: `igel-mcp.exe`, `igel-mcp-configure.exe`, `igel-mcp-<version>-x64.msi` and `igel-mcp-<version>-setup.exe`. The two exes inside the ZIP and the MSI are the signed ones. Files built anywhere else are never signed. The Python package on PyPI is not signed with this certificate.

## How signing works

- Signing happens only in that workflow, and only for a version tag (`v0.1.4` and so on). The login to the signing service is kept in a GitHub environment that takes version tags only. Version tags are pushed by the maintainer.
- The files are signed with SHA-256 and get a time stamp from Certum, so a signature stays valid after the certificate has run out.
- Before a release is published, the build checks every file for a valid signature of this certificate, then runs the install tests on the signed files. If signing fails, there is no release.

## How to check a download

- Right-click the file, Properties, Digital Signatures: the signer is "Open Source Developer Robert Daniel Magasi".
- Or in PowerShell: `Get-AuthenticodeSignature <file>` shows `Valid` and the signer.
- Every release also has a `SHA256SUMS` file: `Get-FileHash <file> -Algorithm SHA256` must show the value listed there.

## Team and roles

| Role | Members |
|---|---|
| Committers and reviewers | [Robert Magasi](https://github.com/rmagasi) |
| Approvers | [Robert Magasi](https://github.com/rmagasi) |

Changes from anyone else come as pull requests and are reviewed before they are merged, see [CONTRIBUTING.md](../CONTRIBUTING.md). All members use multi-factor authentication for GitHub.

## Privacy

igel-mcp sends no information to other networked systems unless the user asks for it:

- It connects only to the UMS database, the UMS IMI or the igel-mcp server that the user configures.
- What it reads goes to the AI app the user connects it to. That app may pass it to its AI provider, under that provider's privacy policy.
- The setup wizard downloads the Microsoft ODBC Driver 18 from Microsoft only when the user clicks Install driver ([Microsoft privacy statement](https://privacy.microsoft.com/privacystatement)).
- No telemetry, no update checks.
