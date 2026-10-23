# ADR-0004: Quota-aware search: ≤ 2 searches per request, batching and TTL cache

- Status: Accepted
- Date: 2026-10-22 · Author: Amith
- Requirements: NFR-2, TQ-6
- Brain notes: [[youtube-quota-costs]]

## Context
search.list costs 100 units of a 10,000/day budget; videos.list costs 1 and takes 50 IDs per call.

## Decision
Limit each request to two search calls (title query, tag/keyword query), batch all lookups 50 IDs per call, cache per-ID and per-query for one hour, and reject any call that would exceed the budget before it is made.

## Consequences
+ ~100 discovery requests/day worst case, far more with cache hits. − Recall is bounded by 2×25 candidates.
