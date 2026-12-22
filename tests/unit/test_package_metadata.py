"""The files that describe the package to PyPI and to the MCP Registry agree."""

import importlib.util
import json
import re
from pathlib import Path

import igel_mcp

ROOT = Path(__file__).resolve().parents[2]


def _hatch_build():
    spec = importlib.util.spec_from_file_location("hatch_build", ROOT / "hatch_build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_one_version_everywhere():
    pyproject = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.MULTILINE).group(1)
    server = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert igel_mcp.__version__ == pyproject
    assert server["version"] == pyproject
    assert [package["version"] for package in server["packages"]] == [pyproject]


def test_server_json_fits_the_registry():
    server = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert server["name"] == "io.github.rmagasi/igel-mcp"
    assert len(server["description"]) <= 100
    assert server["packages"][0]["registryType"] == "pypi"
    assert server["packages"][0]["identifier"] == "igel-mcp"
    secrets = {v["name"] for v in server["packages"][0]["environmentVariables"] if v.get("isSecret")}
    assert secrets == {"IGEL_MCP_DB_PASSWORD", "IGEL_MCP_IMI_PASSWORD"}


def test_readme_carries_the_registry_name():
    server = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert f"mcp-name: {server['name']}" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_description_for_pypi_has_no_repository_links():
    text = _hatch_build().pypi_readme((ROOT / "README.md").read_text(encoding="utf-8"), "9.9.9")
    assert not re.findall(r'\]\((?!https?://|mailto:|#)[^)]+\)|src="(?!https?://)[^"]+"', text)
    assert "[!" not in text
    assert "/blob/v9.9.9/docs/" in text


def test_pypi_readme_rewrites_each_kind_of_link():
    convert = _hatch_build().pypi_readme
    assert convert("[a](docs/install.md#uninstall)", "1.0.0") == "[a](https://github.com/rmagasi/igel-mcp/blob/v1.0.0/docs/install.md#uninstall)"
    assert convert("[a](docs/)", "1.0.0") == "[a](https://github.com/rmagasi/igel-mcp/tree/v1.0.0/docs/)"
    assert convert("[a](LICENSE)", "1.0.0") == "[a](https://github.com/rmagasi/igel-mcp/blob/v1.0.0/LICENSE)"
    assert convert("[a](https://igel-mcp.com) [b](#install)", "1.0.0") == "[a](https://igel-mcp.com) [b](#install)"
    assert convert('<img src="assets/x.png">', "1.0.0") == '<img src="https://raw.githubusercontent.com/rmagasi/igel-mcp/v1.0.0/assets/x.png">'
    assert convert("> [!NOTE]\n> text", "1.0.0") == "> **Note:**\n> text"
