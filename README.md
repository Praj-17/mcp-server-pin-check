# MCP Server Pin Check

[![CI](https://github.com/Praj-17/mcp-server-pin-check/actions/workflows/ci.yml/badge.svg)](https://github.com/Praj-17/mcp-server-pin-check/actions/workflows/ci.yml)

A small Python script that reads your Claude Desktop, Cursor and Claude Code MCP configs and tells you if any of the official MCP reference servers are old or unpinned.

On 5 December 2026 the MCP reference servers shipped release v2.7.0 with fixes for 32 security advisories. Five were rated critical, and all five were in `mcp-server-git`. Most setup guides use `uvx mcp-server-git` or `npx @modelcontextprotocol/server-memory` with no version, so you cannot tell from the config which version actually runs. This script answers that for every config on your machine.

It uses only the Python standard library. No API key, nothing to install.

**Blog post:** [How to Check Your MCP Servers for the mcp-server-git Flaws with a 100-Line Python Script](https://pub.towardsai.net/how-to-check-your-mcp-servers-for-the-mcp-server-git-flaws-with-a-100-line-python-script-ecc5012c422e)

## What it checks

It looks for these five packages and compares the pinned version with the lowest version that carries the v2.7.0 fixes.

| Server | Registry | Fixed in |
|---|---|---|
| `mcp-server-git` | PyPI | 2026.12.5 |
| `mcp-server-fetch` | PyPI | 2026.12.5 |
| `@modelcontextprotocol/server-filesystem` | npm | 2.4.2 |
| `@modelcontextprotocol/server-memory` | npm | 2.2.3 |
| `@modelcontextprotocol/server-everything` | npm | 2.4.1 |

Each match gets one label.

| Label | Meaning |
|---|---|
| `OK` | The pinned version is at or above the fixed one. |
| `OLD` | The config pins a version from before the fix. Bump it. |
| `UNPINNED` | No version, `@latest` or a range like `>=`, so you cannot know what runs. Pin it. |
| `NOTE` | The git server has no `--repository` (or `-r`), so it is not limited to one repo. |

The script exits with code `1` when anything is `OLD` or `UNPINNED`, and `0` otherwise, so you can drop it into CI or a pre-commit hook. A `NOTE` is advice and does not change the exit code.

## Where it looks

| App | File |
|---|---|
| Claude Desktop, macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Claude Desktop, Windows | `~/AppData/Roaming/Claude/claude_desktop_config.json` |
| Claude Desktop, Linux builds | `~/.config/Claude/claude_desktop_config.json` |
| Cursor, global | `~/.cursor/mcp.json` |
| Cursor, this project | `.cursor/mcp.json` |
| Claude Code, user | `~/.claude.json` (including servers nested under each project) |
| Claude Code, this project | `.mcp.json` |

Keep your config somewhere else? Pass the path as an argument and it gets checked too.

## How to run it

You need Python 3.10 or newer (CI tests 3.10, 3.12 and 3.13).

```bash
git clone https://github.com/Praj-17/mcp-server-pin-check.git
cd mcp-server-pin-check
python3 mcp_pin_check.py
```

Check a specific file, for example one of the samples:

```bash
python3 mcp_pin_check.py examples/before.json
```

Or just grab the one file:

```bash
curl -O https://raw.githubusercontent.com/Praj-17/mcp-server-pin-check/main/mcp_pin_check.py
python3 mcp_pin_check.py
```

## Sample output

`examples/before.json` has one unpinned git server, one old fetch server, one correctly pinned filesystem server and one unpinned memory server. This is the real output.

```
$ python3 mcp_pin_check.py examples/before.json

examples/before.json
  [UNPINNED] git: mcp-server-git runs whatever version is cached. Pin it to 2026.12.5 or newer.
  [OLD]      fetch: mcp-server-fetch 2026.11.27 is below 2026.12.5. Upgrade it.
  [OK]       files: @modelcontextprotocol/server-filesystem 2.4.2
  [UNPINNED] memory: @modelcontextprotocol/server-memory runs whatever version is cached. Pin it to 2.2.3 or newer.

Done. 3 server(s) need attention.
```

That run exits with code `1`. The fixed config in `examples/after.json` prints four `OK` lines and exits with `0`. Both runs are in [docs/sample-output.md](docs/sample-output.md).

## Fixing your config

Pin each server in its args. `==` for `uvx`, `@` for `npx`.

```json
{
  "mcpServers": {
    "git": {"command": "uvx", "args": ["mcp-server-git==2026.12.18", "--repository", "/Users/me/code/blog"]},
    "fetch": {"command": "uvx", "args": ["mcp-server-fetch==2026.12.5"]},
    "files": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem@2.4.2", "/Users/me/notes"]},
    "memory": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-memory@2.2.3"]}
  }
}
```

Then restart the app so the old server process goes away, rebuild any Docker image that bundles MCP servers, and run the script again. The versions above were current on 22 Dec 2026, so check PyPI and npm for newer ones before you copy them.

One more habit. Since `mcp-server-git` 2026.12.11, its README says to point the server only at repositories you would happily run git in yourself. So always pass `--repository` with one repo of your own, and open strangers' repos in a sandbox first.

## When the next security release comes out

`MIN_FIXED` at the top of `mcp_pin_check.py` is the only thing to change. Update the versions, push, and CI checks everything again.

## Project layout

```
mcp_pin_check.py          # the checker, standard library only
examples/before.json      # sample config with old and unpinned servers
examples/after.json       # the same config, pinned to fixed versions
docs/sample-output.md     # real output from both samples
tests/                    # pytest tests for every label and exit code
.github/workflows/ci.yml  # runs the tests and the samples on every push
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

The tests cover `OK`, `OLD`, `UNPINNED` (no version, `@latest` and ranges), `NOTE`, both exit codes, nested Claude Code projects, broken JSON and the case where the same file is reached by two paths. They only read small JSON files in a temp folder.

## Sources

- [MCP reference servers v2.7.0 release notes](https://github.com/modelcontextprotocol/servers/releases/tag/v2.7.0)
- [mcp-server-git README and security model](https://github.com/modelcontextprotocol/servers/tree/main/src/git)
- [mcp-server-git on PyPI](https://pypi.org/project/mcp-server-git/)

## Author

Prajwal Waykos. Follow me on [LinkedIn](https://www.linkedin.com/in/prajwal-waykos) and [GitHub](https://github.com/Praj-17), or find me on [Topmate](https://topmate.io/prajwal_waykos).

## License

MIT
