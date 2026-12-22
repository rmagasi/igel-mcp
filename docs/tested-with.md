# Tested with

| What | Version | How |
|---|---|---|
| UMS | 12.15.100 on Windows Server 2025 and on Ubuntu 24.04, Enterprise license | Lab, by hand and with the lab tests in `tests/lab` |
| UMS database | SQL Server 2025, PostgreSQL 16, the embedded database (Apache Derby 10.17), each with the same UMS data. Note: IGEL lists SQL Server 2017, 2019 and 2022 for UMS 12.15.100, the lab ran 2025 | Lab, every database tool on all three |
| IGEL OS | 12.10.1 | Three virtual devices |
| Server mode | Windows Server 2025 as the UMS server, Windows 11 as admin PC | By hand: setup, re-apply, upgrade, uninstall, client files |
| Setup wizard and installer | Windows 11, Windows Server 2025 | By hand on clean virtual machines, install tests in CI |
| AI apps | Claude Desktop | By hand. ChatGPT, GitHub Copilot and Gemini CLI entries are written as their vendors document, less tested |

Not tested: SQL Server 2017 to 2022, other UMS versions (the database tools say so and can refuse, see [Safety](safety.md#safety)), UMS High Availability and Distributed UMS, IGEL Cloud Gateway, fleets beyond the lab and a generated test fleet. Reports are welcome as issues.

---

Back to the [README](../README.md).
