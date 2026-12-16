# PyInstaller spec for igel-mcp.exe, a folder build (exe plus _internal).
# Build with packaging/windows/build.ps1 from a non-editable install, so the
# package data (schema map, skill, setup SQL) is collected from site-packages.
# Several modules load on demand only, they are listed explicitly: the
# database backends and drivers, the sqlglot dialects, uvicorn's loops and
# protocols, the pywin32 service parts.

import re
from importlib.metadata import version as package_version

from PyInstaller.utils.hooks import (collect_data_files, collect_dynamic_libs,
                                     collect_submodules, copy_metadata)
from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct,
                                                 StringTable, VarFileInfo, VarStruct, VSVersionInfo)

hidden = (collect_submodules("igel_mcp") + collect_submodules("uvicorn")
          + collect_submodules("sqlglot.dialects")
          # mcp.cli is the SDK's own command line tool (needs typer), not used
          + collect_submodules("mcp", filter=lambda name: not name.startswith("mcp.cli"))
          + collect_submodules("psycopg") + collect_submodules("psycopg_binary")
          + ["pyodbc", "jpype", "win32timezone", "win32serviceutil", "win32service",
             "servicemanager", "win32cred", "win32crypt"])
datas = (collect_data_files("igel_mcp") + collect_data_files("psycopg_binary")
         + copy_metadata("igel-mcp") + copy_metadata("mcp"))
binaries = collect_dynamic_libs("psycopg_binary")
ICON = "../../assets/brand/igel-mcp.ico"   # relative to this spec file

# Windows version resource. Code signing (for example through SignPath Foundation) requires
# the product name to be the project name and the same product version in
# every file of a build (docs/code-signing-policy.md).
VERSION = package_version("igel-mcp")
NUMS = tuple(([int(n) for n in re.findall(r"\d+", VERSION.split("+")[0])[:3]] + [0, 0, 0, 0])[:4])


def version_info(exe_name: str, description: str) -> VSVersionInfo:
    strings = [StringStruct("CompanyName", "Robert Magasi"),
               StringStruct("FileDescription", description),
               StringStruct("FileVersion", VERSION),
               StringStruct("InternalName", exe_name),
               StringStruct("LegalCopyright", "Copyright 2026 Robert Magasi, Apache License 2.0"),
               StringStruct("OriginalFilename", exe_name + ".exe"),
               StringStruct("ProductName", "igel-mcp"),
               StringStruct("ProductVersion", VERSION)]
    return VSVersionInfo(
        ffi=FixedFileInfo(filevers=NUMS, prodvers=NUMS, mask=0x3F, flags=0x0, OS=0x40004,
                          fileType=0x1, subtype=0x0, date=(0, 0)),
        kids=[StringFileInfo([StringTable("040904B0", strings)]),
              VarFileInfo([VarStruct("Translation", [0x0409, 1200])])])


a = Analysis(["igel_mcp_entry.py"], pathex=[], binaries=binaries, datas=datas,
             hiddenimports=hidden, excludes=["pytest", "tkinter"], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="igel-mcp", console=True,
          upx=False, icon=ICON, version=version_info("igel-mcp", "igel-mcp, read-only MCP server for IGEL UMS"))
# the setup wizard: same files, a WebView2 window (pywebview, Fluent UI Web Components)
v = Analysis(["igel_mcp_configure_entry.py"], pathex=[], binaries=binaries,
             datas=datas + collect_data_files("webview"),
             hiddenimports=hidden + collect_submodules("webview") + ["clr", "clr_loader", "darkdetect"],
             excludes=["pytest", "tkinter"], noarchive=False)
vpyz = PYZ(v.pure)
vexe = EXE(vpyz, v.scripts, [], exclude_binaries=True, name="igel-mcp-configure", console=False,
           upx=False, icon=ICON, version=version_info("igel-mcp-configure", "Configure igel-mcp"))
coll = COLLECT(exe, vexe, a.binaries, v.binaries, a.datas, v.datas,
               strip=False, upx=False, name="igel-mcp")
