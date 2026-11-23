---
title: FR-3 / FR-4 recommendations and engagement analytics
type: project
status: active
created: 2026-11-22
author: ryan
tags: [fr-3, fr-4, recommendations, engagement, analytics]
requirements: [FR-3, FR-4, NFR-2, TQ-6]
---

# FR-3 / FR-4 recommendations and engagement analytics

**Goal:** Implement personalized video recommendations (FR-3) and engagement analytics (FR-4) based on the authorized user's likes, subscriptions, and playlists.

## Design & Architecture
- **Pydantic Schemas:** Data models defining recommendation requests/results, engagement summaries, trends, and category profiles (`src/youtube_mcp/schemas.py`).
- **Recommendation Engine (FR-3):** Analyzes user interaction history (likes, subscriptions, playlists) and ranks candidate videos using TF-IDF and cosine similarity (`src/youtube_mcp/services/recommendations.py`).
- **Engagement Engine (FR-4):** Analyzes activity trends, channel/category distributions, and duration preferences (`src/youtube_mcp/services/engagement.py`, `src/youtube_mcp/services/analytics.py`).
- **Quota Protection (NFR-2, TQ-6):** Pre-flight cost estimation ensuring operations are rejected before making network calls when budget is insufficient (`QuotaTracker`).

## Traceability
- **FR-3 (Recommendations):** Issue #35, PR #22 and PR #36
- **FR-4 (Engagement Analytics):** Issue #14, PR #20 and PR #36
- **NFR-2 / TQ-6 (Quota Awareness):** Issue #4, PR #7
- **FR-3 / FR-4 Schemas:** Issue #2, PR #5
- **Similarity Computation:** Issue #12, PR #13

## Verification & Tests
- `tests/test_recommendations.py`
- `tests/test_engagement.py`
- `tests/integration/test_engagement_pipeline.py`
- `tests/test_quota.py`
- `tests/test_analytics.py`
- `tests/test_trends.py`

## Related Notes
- [[tfidf-cosine-similarity]]
- [[youtube-quota-costs]]
- [[mcp-protocol-basics]]
- [[fr-1-fr-2-discovery]]
