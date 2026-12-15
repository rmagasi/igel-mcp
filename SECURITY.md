# Security policy

## Reporting a vulnerability

Please do not open a public issue for a security problem. Report it privately through GitHub: **Security** tab of this repository, **Report a vulnerability**. I aim to answer within a week. This is a project run in my own time, so there is no guaranteed response time.

Helpful in the report: the igel-mcp version, the setup (database type, IMI, server mode or local), the steps to reproduce and what you expected instead.

## What counts

igel-mcp promises to be read-only and to keep secrets out of its answers. Anything that breaks one of these promises is a vulnerability, for example:

- a write to the UMS, the UMS database or a device
- a request to the UMS that is not a GET on the list of allowed IMI resources, or login and logout, or the `shadow` facet requested
- reading a locked secret column, or a secret that is not masked in an answer
- a tool that is switched off still answering, or the login history reachable while it is off
- a client file whose token can be read without the passphrase
- a request in server mode that gets through without a valid token, or a permission-bound client that reaches the database tools or data its UMS account may not see
- credentials in logs, error messages or answers

Problems in IGEL UMS or IGEL OS themselves are for IGEL, not for this project.

## Supported versions

Only the latest release gets fixes.
