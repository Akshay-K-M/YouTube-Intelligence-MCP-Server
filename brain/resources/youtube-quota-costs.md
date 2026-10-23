---
title: YouTube API quota costs
type: resource
status: distilled
created: 2026-10-22
author: amith
tags: [youtube, quota]
requirements: [NFR-2, TQ-6]
---

# YouTube API quota costs

- Default: **10,000 units/day** per project (do not create extra projects to get more).
- `search.list` = **100**; `videos.list`, `channels.list`, `playlistItems.list` = **1**; write calls (e.g. `playlists.insert`) = 50.
- `videos.list` / `channels.list` accept up to **50 IDs per call** → always batch.
- Errors: `quotaExceeded` (403), `rateLimitExceeded`, `youtubeSignupRequired` (account has no channel), `authError`.
- Strategy: cache, batch, ≤ 2 searches per request, reject before calling when budget is short (ADR-0004).

Related: [[youtube-api-no-related-endpoint]], [[fr-1-fr-2-discovery]].
