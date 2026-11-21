---
name: local-check
description: Build and test the MCP server, start it locally, invoke one read-only fixture fetch, and report PASS or FAIL for every step.
---

# local-check

Use this skill to confirm that the project works on a team member's machine without live YouTube credentials or writes.

## Procedure

1. Verify the project is built by compiling `src/` and `scripts/`.
2. Run `python3 -m pytest -q`.
3. Start `python3 -m youtube_mcp.server` with `YT_PROVIDER=fixture`.
4. Invoke one read-only fixture search from `MockProvider`.
5. Report PASS or FAIL independently for build, tests, server startup, and the fixture fetch.
6. Stop the server process and clean up after every result.

Run:

```bash
python3 scripts/local_check.py
```

The command exits non-zero if any required step fails and never creates or confirms a real playlist.

Source: [[mcp-protocol-basics]].
