# local-check Design

Requirement: SK-2 · Owner: Anurag · Issue: #27

`local-check` will be the repeatable pre-flight workflow for a team member's machine. Its first implementation must report each step independently and return a non-zero result if any required step fails.

## Workflow

1. **Build**: install the project in an isolated environment and compile the `src/` package.
2. **Test**: run the automated suite against deterministic mocks and fixtures.
3. **Start**: launch the MCP server with a bounded lifetime and capture stderr separately from protocol stdout.
4. **Read-only fetch**: invoke one safe read operation in fixture mode; no playlist write is permitted.
5. **Report**: print a table containing step, command, status, duration, and useful failure output.

## Safety and portability

- Default to `YT_PROVIDER=fixture`; live API access is opt-in and never used by CI.
- Read secrets from the environment or an external path; never print them.
- Clean up the server process even when a step fails.
- Use a timeout for startup and the read-only request.
- Preserve the MCP protocol on stdout and send diagnostics to stderr.
- Exit non-zero when build, tests, startup, fetch, or cleanup fails.

## Inputs and outputs

The command will accept an optional provider mode and test selector. Its human-readable report is suitable for a demo, while an optional machine-readable result can be consumed by CI. The implementation and live demonstration are scheduled after this Day 1 design.

Source: [[mcp-protocol-basics]]. Related requirements: [[youtube-quota-costs]].