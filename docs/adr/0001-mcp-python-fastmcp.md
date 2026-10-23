# ADR-0001: Build the server in Python with the official MCP SDK (FastMCP), stdio transport

- Status: Accepted
- Date: 2026-10-22 · Author: Amith
- Requirements: NFR-7, NFR-10
- Brain notes: [[mcp-protocol-basics]]

## Context
We need an MCP server usable from Claude, ChatGPT and Gemini clients. The team knows Python; the official SDK handles protocol details; stdio is the simplest transport for local-check and demos.

## Decision
Use the official `mcp` Python SDK pinned to `<2` (FastMCP API) and expose tools/resources through decorators. Run over stdio. Logging goes to stderr because stdout carries the protocol.

## Consequences
+ Little boilerplate, tools get JSON schemas from type hints. − SDK 2.x renamed FastMCP, so the dependency is pinned until we migrate (tracked as an issue).
