---
title: FR-3 and FR-4 — Recommendations and Engagement Analytics (Ryan)
type: project
status: distilled
created: 2026-11-22
author: ryan
tags: [fr-3, fr-4, recommendations, engagement, analytics, quota]
requirements: [FR-3, FR-4, NFR-2, TQ-6]
---

# FR-3 and FR-4 — Recommendations and Engagement Analytics

**Owner:** Ryan  
**Issues:** #35 (FR-3), #14 (FR-4), #4 (NFR-2/TQ-6), #2 (schemas), #12 (similarity engine)  
**PRs:** #22 (recommendation engine v1), #36 (server tools + report), #20 (FR-4 analytics), #7 (quota tracker), #5 (Pydantic schemas), #13 (similarity engine)

## Implementation Summary

### FR-3 — Video Recommendations (`src/youtube_mcp/services/recommendations.py`)
- Builds a **weighted preference profile** from the user's liked videos, subscriptions, and playlists.
- Candidate videos are retrieved via `search.list` and ranked by **TF-IDF + cosine similarity** against the profile.
- Liked videos are excluded from results by default (`exclude_liked=True`).
- Exposed as the `get_video_recommendations` MCP tool.

### FR-4 — Engagement Analytics (`src/youtube_mcp/services/engagement.py`, `analytics.py`)
- Analyses liked videos, subscriptions, and playlists independently.
- Reports: top channels, top categories, average duration, duration preference bucket, monthly trend, and optional period comparison.
- Subscription analysis derives category distributions from YouTube topic labels.
- Playlist analysis de-duplicates videos across scanned playlists in the combined `AnalyticsReport`.
- Exposed as the `get_engagement_report` MCP tool.

### Pydantic Schemas (`src/youtube_mcp/schemas.py`)
Added for FR-3/FR-4 (Issue #2, PR #5): `VideoMetadata`, `SubscribedChannel`, `UserLikesModel`, `UserPlaylistsModel`, `AnalyticsReport`, `PeriodSummary`, `SubscriptionReport`, `SubscriptionPeriodSummary`, `PlaylistSummary`, `PlaylistsReport`, `EngagementReport`, `RecommendationResult`.

### Similarity Engine (`src/youtube_mcp/services/similarity.py`)
Issue #12, PR #13 — TF-IDF and cosine similarity (`SimilarityScorer`) used by both FR-1/FR-2 and FR-3.

## Quota Behaviour (NFR-2 / TQ-6)
- Both tools perform a **pre-flight quota check** before any network call (Issue #4, PR #7).
- `recommend_videos` reserves: `search.list` (100) + `videos.list` (1) + source page reads.
- `build_engagement_report` reserves worst-case page reads per selected source.
- On budget shortfall a `QuotaExceededError` is raised immediately; `current_usage` stays at 0.
- The MCP layer maps `QuotaExceededError` → `{"error": {"code": "quota_exceeded", ...}}`.

## Tests
- `tests/test_recommendations.py` — unit tests for FR-3: ordering, exclusion, sources, weights, quota guard.
- `tests/test_engagement.py` — unit tests for FR-4: subscription categories, playlist report, quota estimation.
- `tests/integration/test_engagement_pipeline.py` — full pipeline over `MockProvider` (offline).
- `tests/test_quota.py` — `QuotaTracker` lifecycle: init, consumption, exceeded, day reset.
- `tests/test_analytics.py`, `tests/test_trends.py` — analytics sub-modules.

## Related Notes
- [[tfidf-cosine-similarity]]
- [[youtube-quota-costs]]
- [[mcp-protocol-basics]]
- [[fr-1-fr-2-discovery]]
