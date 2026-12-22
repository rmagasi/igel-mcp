"""tools/release.py sets the version in every file that carries it, or in none."""

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FILES = ["pyproject.toml", "src/igel_mcp/__init__.py", "server.json", "uv.lock", "CHANGELOG.md"]
NOTES = "## [Unreleased]\n\n### Fixed\n\n- **Something.** It works again.\n\n"


def _tool():
    spec = importlib.util.spec_from_file_location("release_tool", ROOT / "tools" / "release.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _tool()


@pytest.fixture
def repo(tmp_path):
    """A copy of the five files, with an Unreleased section in the changelog."""
    for name in FILES:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, tmp_path / name)
    text = tool.read(tmp_path / "CHANGELOG.md")
    text = tool.UNRELEASED.sub("", text)                       # the real file may or may not have one
    tool.write(tmp_path / "CHANGELOG.md", text.replace("## [", NOTES + "## [", 1))
    return tmp_path


def _texts(root):
    return {name: tool.read(root / name) for name in FILES}


def _changed_lines(before, after):
    old, new = before.split("\n"), after.split("\n")
    assert len(old) == len(new)
    return sum(a != b for a, b in zip(old, new))


def _next(root):
    major, minor, patch = map(int, tool.current_version(root).split("."))
    return f"{major}.{minor}.{patch + 1}"


def test_sets_the_version_in_every_file(repo, capsys):
    before, new = _texts(repo), _next(repo)
    assert tool.main([new, "--date", "2030-01-02", "--root", str(repo)]) == 0
    after = _texts(repo)
    assert f'\nversion = "{new}"\n' in after["pyproject.toml"]
    assert f'__version__ = "{new}"' in after["src/igel_mcp/__init__.py"]
    server = json.loads(after["server.json"])
    assert [server["version"]] + [p["version"] for p in server["packages"]] == [new, new]
    assert f'name = "igel-mcp"\nversion = "{new}"\n' in after["uv.lock"]
    assert f"## [{new}] - 2030-01-02\n\n### Fixed" in after["CHANGELOG.md"]
    assert "[Unreleased]" not in after["CHANGELOG.md"]
    changed = {name: _changed_lines(before[name], after[name]) for name in FILES}
    assert changed == {"pyproject.toml": 1, "src/igel_mcp/__init__.py": 1, "server.json": 2,
                       "uv.lock": 1, "CHANGELOG.md": 1}
    assert f"-> {new}" in capsys.readouterr().out


def test_check_writes_nothing(repo, capsys):
    before = _texts(repo)
    assert tool.main([_next(repo), "--check", "--root", str(repo)]) == 0
    assert _texts(repo) == before
    assert "would set" in capsys.readouterr().out


@pytest.mark.parametrize("version", ["same", "0.0.9", "1.2", "v9.9.9", "9.9.9rc1"])
def test_refuses_a_version_that_does_not_fit(repo, capsys, version):
    before = _texts(repo)
    version = tool.current_version(repo) if version == "same" else version
    assert tool.main([version, "--root", str(repo)]) == 1
    assert _texts(repo) == before
    assert capsys.readouterr().err.startswith("release: ")


def test_refuses_a_date_that_is_none(repo, capsys):
    assert tool.main([_next(repo), "--date", "31.12.2030", "--root", str(repo)]) == 1
    assert "not a date" in capsys.readouterr().err


def test_refuses_without_release_notes(repo, capsys):
    path = repo / "CHANGELOG.md"
    tool.write(path, tool.read(path).replace("- **Something.** It works again.\n", ""))
    before = _texts(repo)
    assert tool.main([_next(repo), "--root", str(repo)]) == 1
    assert "no entry" in capsys.readouterr().err
    tool.write(path, tool.UNRELEASED.sub("", tool.read(path)))
    assert tool.main([_next(repo), "--root", str(repo)]) == 1
    assert "no '## [Unreleased]' section" in capsys.readouterr().err
    assert _texts(repo)["pyproject.toml"] == before["pyproject.toml"]


@pytest.mark.parametrize("name, old, new", [
    ("src/igel_mcp/__init__.py", '__version__ = "', '__version__ = "9'),
    ("server.json", '"version": "', '"version": "9'),
    ("uv.lock", 'name = "igel-mcp"\nversion = "', 'name = "igel-mcp"\nversion = "9'),
])
def test_changes_no_file_when_one_disagrees(repo, capsys, name, old, new):
    tool.write(repo / name, tool.read(repo / name).replace(old, new, 1))
    before = _texts(repo)
    assert tool.main([_next(repo), "--root", str(repo)]) == 1
    assert _texts(repo) == before
    assert capsys.readouterr().err.startswith("release: ")


def test_refuses_a_version_the_changelog_already_has(repo, capsys):
    new = _next(repo)
    path = repo / "CHANGELOG.md"
    tool.write(path, tool.read(path) + f"\n## [{new}] - 2020-01-01\n\n- old\n")
    assert tool.main([new, "--root", str(repo)]) == 1
    assert "already has a section" in capsys.readouterr().err
