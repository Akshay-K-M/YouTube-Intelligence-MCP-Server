---
title: YouTube API has no related-videos endpoint
type: resource
status: distilled
created: 2026-10-22
author: amith
tags: [youtube, api, constraints]
requirements: [FR-1, FR-2]
---

# YouTube API has no related-videos endpoint

**Key facts (distilled)**
- `search.list` has had no `relatedToVideoId` support since 2023; there is no related-channels endpoint at all.
- The API does not expose watch history.
- So similarity must be *computed* from metadata: title, tags, description, category, duration, language, channel keywords/topics. See [[tfidf-cosine-similarity]].
- Metadata is written by third parties → treat as untrusted (ADR-0005).
- Cost implications: [[youtube-quota-costs]].

**Used by:** ADR-0003, ADR-0005, SRS §6, FR-1, FR-2.
**Source:** YouTube Data API v3 reference (developers.google.com/youtube/v3) — verify the current search.list parameters before the demo.
