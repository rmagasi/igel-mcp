# Fixture versions

| Item | Version |
|---|---|
| UMS | 12.15.100 on Ubuntu 24.04, PostgreSQL 16, Enterprise NFR license |
| IGEL OS | 12.10.1+2 on two VMware VMs |
| Captured | 2026-11-24, IMI v3 as UMS administrator `mcp-readonly` |

`imi/` holds IMI v3 responses. Sanitised: MAC addresses and unit IDs, IP
addresses and host names replaced with fixed fake values (AABBCC00000x,
192.0.2.x, example.test). Profile names `Test-*` come from the priority test
of 2026-11-24.

The database schema dump (`schema-rmlogin.sql`) stays local and out of git.
