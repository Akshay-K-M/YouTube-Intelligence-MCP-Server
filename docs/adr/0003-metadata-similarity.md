# ADR-0003: Compute similarity locally from metadata (TF-IDF + cosine + weighted score)

- Status: Accepted
- Date: 2026-10-22 · Author: Amith
- Requirements: FR-1, FR-2
- Brain notes: [[youtube-api-no-related-endpoint]], [[tfidf-cosine-similarity]]

## Context
YouTube Data API v3 has no related-videos or related-channels endpoint, and scraping is forbidden.

## Decision
Gather candidates with `search.list`, fetch full metadata in batches, then rank locally: TF-IDF cosine over title/tags/description (weight 0.55), tag Jaccard (0.20), category match (0.10), duration closeness (0.10), language match (0.05). Channels use text, keywords, topics, recent upload titles and subscriber-scale closeness. The score breakdown is returned so results are explainable.

## Consequences
+ Transparent, dependency-free, testable. − Quality is limited by metadata; weights are hand-tuned and may need tuning with real data.
