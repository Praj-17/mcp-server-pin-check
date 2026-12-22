"""Tests for mcp_pin_check.py. They only read small JSON files in a temp folder."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "mcp_pin_check.py"
sys.path.insert(0, str(ROOT))

import mcp_pin_check as pc  # noqa: E402


def run(tmp_path, *files):
    """Run the script with HOME and the working folder pointed at tmp_path."""
    env = dict(os.environ, HOME=str(tmp_path), USERPROFILE=str(tmp_path))
    result = subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, files)],
        cwd=tmp_path, env=env, capture_output=True, text=True,
    )
    return result.returncode, result.stdout


def config(tmp_path, servers, name="config.json"):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
    return path


# Version parsing and package matching

def test_versions_compare_as_numbers():
    assert pc.as_tuple("2026.12.18") > pc.as_tuple("2026.12.5")
    assert pc.as_tuple("2.4.10") > pc.as_tuple("2.4.2")


@pytest.mark.parametrize("arg, expected", [
    ("mcp-server-git", ("mcp-server-git", None)),
    ("mcp-server-git==2026.12.5", ("mcp-server-git", "2026.12.5")),
    ("mcp-server-git@2026.12.18", ("mcp-server-git", "2026.12.18")),
    ("mcp-server-git@latest", ("mcp-server-git", None)),
    ("mcp-server-git>=2026.11.1", ("mcp-server-git", None)),
    ("@modelcontextprotocol/server-memory@2.2.3", ("@modelcontextprotocol/server-memory", "2.2.3")),
    ("@modelcontextprotocol/server-memory", ("@modelcontextprotocol/server-memory", None)),
    ("uvx", None),
    ("-y", None),
    ("@modelcontextprotocol/server-time", None),
])
def test_find_package(arg, expected):
    assert pc.find_package(arg) == expected


# The four labels and the exit codes

def test_ok_exits_zero(tmp_path):
    path = config(tmp_path, {
        "git": {"command": "uvx", "args": ["mcp-server-git==2026.12.18", "--repository", "/repo"]},
        "files": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem@2.4.2"]},
    })
    code, out = run(tmp_path, path)
    assert code == 0
    assert "[OK]       git: mcp-server-git 2026.12.18" in out
    assert "[OK]       files: @modelcontextprotocol/server-filesystem 2.4.2" in out
    assert "Done. 0 server(s) need attention." in out
    assert "[NOTE]" not in out


def test_old_exits_one(tmp_path):
    path = config(tmp_path, {"fetch": {"command": "uvx", "args": ["mcp-server-fetch==2026.11.27"]}})
    code, out = run(tmp_path, path)
    assert code == 1
    assert "[OLD]      fetch: mcp-server-fetch 2026.11.27 is below 2026.12.5." in out


def test_unpinned_exits_one(tmp_path):
    path = config(tmp_path, {
        "memory": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-memory"]},
        "latest": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-everything@latest"]},
    })
    code, out = run(tmp_path, path)
    assert code == 1
    assert "[UNPINNED] memory: @modelcontextprotocol/server-memory" in out
    assert "[UNPINNED] latest: @modelcontextprotocol/server-everything" in out
    assert "Done. 2 server(s) need attention." in out


def test_note_when_git_has_no_repository(tmp_path):
    path = config(tmp_path, {"git": {"command": "uvx", "args": ["mcp-server-git==2026.12.18"]}})
    code, out = run(tmp_path, path)
    assert "[NOTE]     git: no --repository given" in out
    assert code == 0  # a NOTE is advice, not a failure


@pytest.mark.parametrize("flag", [["--repository", "/repo"], ["-r", "/repo"], ["--repository=/repo"]])
def test_no_note_when_repository_is_given(tmp_path, flag):
    path = config(tmp_path, {"git": {"command": "uvx", "args": ["mcp-server-git==2026.12.18", *flag]}})
    _, out = run(tmp_path, path)
    assert "[NOTE]" not in out


def test_other_servers_are_ignored(tmp_path):
    path = config(tmp_path, {
        "time": {"command": "uvx", "args": ["mcp-server-time"]},
        "custom": {"command": "node", "args": ["my-server.js"]},
    })
    code, out = run(tmp_path, path)
    assert code == 0
    assert "Done. 0 server(s) need attention." in out


# Finding config files

def test_no_config_found(tmp_path):
    code, out = run(tmp_path)
    assert code == 0
    assert "No MCP config files found." in out


def test_finds_default_locations_and_nested_projects(tmp_path):
    # Claude Code keeps project servers nested under "projects" in ~/.claude.json
    (tmp_path / ".claude.json").write_text(json.dumps({
        "projects": {"/home/me/app": {"mcpServers": {
            "git": {"command": "uvx", "args": ["mcp-server-git", "--repository", "/home/me/app"]},
        }}},
    }), encoding="utf-8")
    code, out = run(tmp_path)
    assert code == 1
    assert "[UNPINNED] git: mcp-server-git" in out


def test_same_file_is_checked_once(tmp_path):
    # Run from the home folder: ~/.cursor/mcp.json and ./.cursor/mcp.json are one file
    config(tmp_path, {"git": {"command": "uvx", "args": ["mcp-server-git", "-r", "/repo"]}},
           name=".cursor/mcp.json")
    code, out = run(tmp_path)
    assert code == 1
    assert out.count("[UNPINNED]") == 1
    assert "Done. 1 server(s) need attention." in out


def test_broken_json_is_reported_not_fatal(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    code, out = run(tmp_path, bad)
    assert code == 0
    assert "could not read" in out


# The sample configs shipped in examples/

def test_example_before_matches_the_blog_post(tmp_path):
    code, out = run(tmp_path, ROOT / "examples" / "before.json")
    assert code == 1
    assert out.count("[UNPINNED]") == 2
    assert out.count("[OLD]") == 1
    assert out.count("[OK]") == 1
    assert "Done. 3 server(s) need attention." in out


def test_example_after_is_clean(tmp_path):
    code, out = run(tmp_path, ROOT / "examples" / "after.json")
    assert code == 0
    assert out.count("[OK]") == 4
