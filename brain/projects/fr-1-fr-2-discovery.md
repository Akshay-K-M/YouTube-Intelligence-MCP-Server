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
**Code:** `src/youtube_mcp/services/video_discovery.py` (FR-1), `src/youtube_mcp/services/channel_discovery.py` (FR-2), and `src/youtube_mcp/video_discovery_tool.py` (MCP registration).
**Tests:** `tests/integration/test_fr1_discovery.py`, `tests/integration/test_fr2_discovery.py`, and `tests/test_similarity.py`.
**Knowledge:** [[youtube-api-no-related-endpoint]], [[tfidf-cosine-similarity]], [[youtube-quota-costs]], [[mcp-protocol-basics]].
**Issues/PRs:** FR-1 issue #25 and PR #26. FR-2 issue #29 and PR #30.
