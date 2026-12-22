"""Scan MCP config files for old or unpinned MCP reference servers."""
import json
import re
import sys
from pathlib import Path

# Lowest versions that carry the v2.7.0 security fixes (5 Dec 2026)
MIN_FIXED = {
    "mcp-server-git": "2026.12.5",
    "mcp-server-fetch": "2026.12.5",
    "@modelcontextprotocol/server-filesystem": "2.4.2",
    "@modelcontextprotocol/server-memory": "2.2.3",
    "@modelcontextprotocol/server-everything": "2.4.1",
}

HOME = Path.home()
CONFIG_FILES = [
    HOME / "Library/Application Support/Claude/claude_desktop_config.json",  # Claude Desktop, macOS
    HOME / "AppData/Roaming/Claude/claude_desktop_config.json",              # Claude Desktop, Windows
    HOME / ".config/Claude/claude_desktop_config.json",                      # Claude Desktop, Linux builds
    HOME / ".cursor/mcp.json",                                               # Cursor, global
    HOME / ".claude.json",                                                   # Claude Code, user
    Path(".cursor/mcp.json"),                                                # Cursor, this project
    Path(".mcp.json"),                                                       # Claude Code, this project
]


def as_tuple(version):
    return tuple(int(p) for p in re.findall(r"\d+", version))


def find_package(arg):
    """Return (package, pinned_version or None) if arg names a reference server."""
    for pkg in MIN_FIXED:
        if arg == pkg or arg.startswith(pkg + "@latest"):
            return pkg, None
        if arg.startswith(pkg + "=="):          # uvx mcp-server-git==2026.12.5
            return pkg, arg.split("==", 1)[1]
        if arg.startswith(pkg + "@"):           # npx @scope/server-x@2.4.2
            return pkg, arg[len(pkg) + 1:]
        if arg.startswith(pkg) and arg[len(pkg):][:1] in ("<", ">", "~", "!"):
            return pkg, None                    # a range like >=2026.11.1 moves too
    return None


def walk_servers(data):
    """Yield (name, server_dict) from mcpServers blocks anywhere in the file."""
    if isinstance(data, dict):
        for key, value in data.items():
            if key == "mcpServers" and isinstance(value, dict):
                yield from value.items()
            else:
                yield from walk_servers(value)
    elif isinstance(data, list):
        for item in data:
            yield from walk_servers(item)


def check_file(path):
    problems = 0
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        print(f"  could not read {path}: {err}")
        return 0
    for name, server in walk_servers(data):
        if not isinstance(server, dict):
            continue
        parts = [str(server.get("command", ""))] + [str(a) for a in server.get("args", [])]
        for part in parts:
            hit = find_package(part)
            if not hit:
                continue
            pkg, pinned = hit
            minimum = MIN_FIXED[pkg]
            if pinned is None:
                print(f"  [UNPINNED] {name}: {pkg} runs whatever version is cached. Pin it to {minimum} or newer.")
                problems += 1
            elif as_tuple(pinned) < as_tuple(minimum):
                print(f"  [OLD]      {name}: {pkg} {pinned} is below {minimum}. Upgrade it.")
                problems += 1
            else:
                print(f"  [OK]       {name}: {pkg} {pinned}")
            limited = any(p in ("--repository", "-r") or p.startswith("--repository=") for p in parts)
            if pkg == "mcp-server-git" and not limited:
                print(f"  [NOTE]     {name}: no --repository given, so the git server is not limited to one repo.")
    return problems


def main():
    extra = [Path(p) for p in sys.argv[1:]]
    total = 0
    found_any = False
    seen = set()
    for path in CONFIG_FILES + extra:
        if path.is_file() and path.resolve() not in seen:
            seen.add(path.resolve())                # same file via two paths
            found_any = True
            print(f"\n{path}")
            total += check_file(path)
    if not found_any:
        print("No MCP config files found. Pass a path as an argument to check one.")
    print(f"\nDone. {total} server(s) need attention.")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()

