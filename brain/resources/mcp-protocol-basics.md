---
title: Model Context Protocol basics
type: resource
status: distilled
created: 2026-10-22
author: amith
tags: [mcp, protocol]
requirements: [NFR-7, SK-5]
---

# Model Context Protocol (MCP) basics

- MCP lets an AI **client** connect to a **server** exposing three primitives: **tools** (actions the model can call), **resources** (readable data addressed by URI), **prompts** (templates).
- Transports: **stdio** (local process, used here) and streamable HTTP.
- With stdio, **never print to stdout** — it carries JSON-RPC. Log to stderr.
- Tool *annotations* (`readOnlyHint` etc.) tell clients which tools are safe to auto-approve.
- Tool inputs get JSON Schema from Python type hints in FastMCP.

Used by ADR-0001, ADR-0002. See also [[fr-1-fr-2-discovery]].
