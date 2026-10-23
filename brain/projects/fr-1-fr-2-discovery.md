---
title: FR-1 / FR-2 discovery feature
type: project
status: distilled
created: 2026-10-22
author: amith
tags: [fr-1, fr-2, discovery]
requirements: [FR-1, FR-2]
---

# FR-1 / FR-2 discovery feature

**Goal:** similar videos and similar channels from metadata.
**Design:** ADR-0002 (provider), ADR-0003 (scoring), ADR-0004 (quota), ADR-0005 (untrusted data).
**Code:** `src/ytmcp/discovery.py`, `similarity.py`, `providers/`, `server.py`.
**Tests:** `tests/test_discovery.py`, `test_youtube_api_provider.py`, `test_mcp_server.py`.
**Knowledge:** [[youtube-api-no-related-endpoint]], [[tfidf-cosine-similarity]], [[youtube-quota-costs]], [[mcp-protocol-basics]].
**Issues/PRs:** #TBD (fill in real numbers — SB-1).
