# Sample output

Real output from running the checker on the two configs in `examples/` (Python 3, 22 Dec 2026). The same run happens in GitHub Actions on every push, and the CI run summary shows it too.

## examples/before.json

```
$ python3 mcp_pin_check.py examples/before.json

examples/before.json
  [UNPINNED] git: mcp-server-git runs whatever version is cached. Pin it to 2026.12.5 or newer.
  [OLD]      fetch: mcp-server-fetch 2026.11.27 is below 2026.12.5. Upgrade it.
  [OK]       files: @modelcontextprotocol/server-filesystem 2.4.2
  [UNPINNED] memory: @modelcontextprotocol/server-memory runs whatever version is cached. Pin it to 2.2.3 or newer.

Done. 3 server(s) need attention.
$ echo $?
1
```

## examples/after.json

```
$ python3 mcp_pin_check.py examples/after.json

examples/after.json
  [OK]       git: mcp-server-git 2026.12.18
  [OK]       fetch: mcp-server-fetch 2026.12.5
  [OK]       files: @modelcontextprotocol/server-filesystem 2.4.2
  [OK]       memory: @modelcontextprotocol/server-memory 2.2.3

Done. 0 server(s) need attention.
$ echo $?
0
```

