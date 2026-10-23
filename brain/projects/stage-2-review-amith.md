---
title: Stage 2 review note (Amith)
type: review
status: distilled
created: 2026-10-22
author: amith
tags: [review, stage-2]
requirements: [SB-2]
---

# Stage 2 review — Amith

**What worked:** provider interface made tests fast and offline; score breakdown made ranking debuggable.
**What did not:** FastMCP API changed in SDK 2.x (pinned <2); first scoring weights over-rewarded duration.
**What to change:** tune weights with real data once Akshay's wrapper is live; add recorded fixtures from a real API run (with user data removed).
Links: [[fr-1-fr-2-discovery]], [[tfidf-cosine-similarity]].
