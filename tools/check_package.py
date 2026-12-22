"""Build the package the way a release does and check what comes out.

    uv run --no-project tools/check_package.py [--out DIR] [--tag v0.1.3]

Checks: the versions agree, the wheel holds the code and its data files, the
description for PyPI carries the MCP Registry ownership line and no link that
only works inside the repository, the source package leaves out the website
and the pictures, and the wheel installs into a clean environment and starts.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SDIST_LEAVES_OUT = (".github/", "assets/", "docs/img/", "packaging/", "website/")
SDIST_MAX_BYTES = 1_000_000


def run(*cmd: str, **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, text=True, capture_output=True, **kwargs)


def tools_of(executable: Path, home: Path) -> tuple[str, int]:
    """Start the installed server without any configuration and list its tools."""
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(home), "USERPROFILE": str(home)}
    for name in ("SYSTEMROOT", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP"):
        if name in os.environ:
            env[name] = os.environ[name] if name in ("SYSTEMROOT", "TEMP", "TMP") else str(home)
    proc = subprocess.Popen([str(executable)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, env=env, text=True, cwd=str(home))
    try:
        def send(message: dict) -> None:
            proc.stdin.write(json.dumps(message) + "\n")
            proc.stdin.flush()

        send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "check_package", "version": "0"}}})
        first = json.loads(proc.stdout.readline())
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        second = json.loads(proc.stdout.readline())
        return first["result"]["serverInfo"]["version"], len(second["result"]["tools"])
    finally:
        proc.kill()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, help="keep the built files in this folder (default: a temporary folder)")
    parser.add_argument("--tag", help="the release tag, it must name the version in pyproject.toml")
    args = parser.parse_args()
    problems: list[str] = []

    version = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.MULTILINE).group(1)
    server = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    if args.tag and args.tag.removeprefix("v") != version:
        problems.append(f"tag {args.tag} does not name the version {version} of pyproject.toml")
    if server["version"] != version or any(package.get("version") != version for package in server["packages"]):
        problems.append(f"server.json does not name the version {version} of pyproject.toml")
    if len(server["description"]) > 100:
        problems.append("server.json: the description is longer than the 100 characters the MCP Registry accepts")

    work = Path(tempfile.mkdtemp(prefix="igel-mcp-package-"))
    out = (args.out or work / "dist").resolve()
    shutil.rmtree(out, ignore_errors=True)
    run("uv", "build", "--out-dir", str(out), cwd=str(ROOT))
    wheel = next(out.glob("*.whl"))
    sdist = next(out.glob("*.tar.gz"))

    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        metadata = archive.read(next(n for n in names if n.endswith(".dist-info/METADATA"))).decode("utf-8")
    modules = [n for n in names if n.startswith("igel_mcp/") and n.endswith(".py")]
    if "igel_mcp/server.py" not in names or len(modules) < 30:
        problems.append(f"wheel: the code is missing ({len(modules)} modules)")
    for label, needle, least in (("schema map", "igel_mcp/docs/schema-map", 1), ("skill", "igel_mcp/skill_files/", 1), ("SQL scripts", "igel_mcp/sql_files/", 3)):
        if sum(needle in n for n in names) < least:
            problems.append(f"wheel: {label} missing")
    head, _, description = metadata.partition("\n\n")
    if f"mcp-name: {server['name']}" not in description:
        problems.append(f"description: the line 'mcp-name: {server['name']}' is missing, the MCP Registry checks it")
    relative = re.findall(r'\]\((?!https?://|mailto:|#)[^)]+\)|src="(?!https?://)[^"]+"', description)
    if relative:
        problems.append(f"description: {len(relative)} links only work inside the repository, first: {relative[0]}")
    if "Project-URL: Homepage, https://igel-mcp.com" not in head:
        problems.append("metadata: the Homepage URL is missing")

    with tarfile.open(sdist) as archive:
        members = [m.name.split("/", 1)[1] for m in archive.getmembers() if "/" in m.name]
    for required in ("hatch_build.py", "README.md", "LICENSE", "src/igel_mcp/server.py", "docs/schema-map-ums-12.15.100.md"):
        if required not in members:
            problems.append(f"source package: {required} missing")
    extra = [m for m in members if m.startswith(SDIST_LEAVES_OUT)]
    if extra:
        problems.append(f"source package: carries {len(extra)} files it should leave out, first: {extra[0]}")
    if sdist.stat().st_size > SDIST_MAX_BYTES:
        problems.append(f"source package: {sdist.stat().st_size} bytes, more than {SDIST_MAX_BYTES}")

    # install the wheel into a clean environment, with the dependency versions of uv.lock
    constraints = work / "constraints.txt"
    run("uv", "export", "--frozen", "--no-emit-project", "--no-hashes", "-o", str(constraints), cwd=str(ROOT))
    venv = work / "venv"
    run("uv", "venv", "--quiet", str(venv))
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    run("uv", "pip", "install", "--quiet", "--python", str(python), "--constraint", str(constraints), str(wheel))
    home = work / "home"
    home.mkdir()
    executable = venv / ("Scripts/igel-mcp.exe" if os.name == "nt" else "bin/igel-mcp")
    started_version, tool_count = tools_of(executable, home)
    if started_version != version:
        problems.append(f"the installed server reports version {started_version}, not {version}")
    if tool_count < 30:
        problems.append(f"the installed server lists only {tool_count} tools")

    summary = (f"package {version}: wheel {wheel.stat().st_size // 1024} KB with {len(modules)} modules, "
               f"source package {sdist.stat().st_size // 1024} KB, installs and lists {tool_count} tools")
    shutil.rmtree(work, ignore_errors=True)   # the built files stay when --out names a folder
    if problems:
        print(f"{len(problems)} problem(s):", file=sys.stderr)
        for problem in problems:
            print("  " + problem, file=sys.stderr)
        return 1
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
