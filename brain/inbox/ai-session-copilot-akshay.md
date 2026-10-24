---
title: AI session — Copilot — Akshay
type: ai-session
status: inbox
created: 2026-10-23
author: akshay
tags: [ai-session]
requirements: [FR-5, TQ-4, TQ-6]
---

# AI session — Copilot — Akshay

**Goal:** Build the YouTube provider layer and the FR-5 playlist workflow with confirmation.

## What worked
- Prompts naming the files, existing classes and rules (extend `BaseYouTubeProvider`, don't touch `QuotaTracker`) kept teammates' code intact.
- Stating the safety rules up front (confirmation in code, quota check before calls, no secrets in tests) gave the right structure first time.
- Asking for tests in the same prompt.

## What failed
- Mock videos already had durations, so tests passed while real search returned 0 seconds. Had to send another api call to fetch durations in live testing.
- My first prompt assumed a new provider class when `BaseYouTubeProvider` already existed. Reading base.py (Ryan's implementation) brought me up to track.

## Human review
Tests were run locally, `git status` checked to keep `secrets/` out, and the flow verified live (propose made no writes, confirm created one playlist). No tokens or personal data were pasted into any AI tool.

Links: [[index]], [[stage-review-akshay]], [[oauth-testing-mode]].