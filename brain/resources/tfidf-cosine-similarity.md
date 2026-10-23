---
title: TF-IDF, cosine similarity and weighted scoring
type: resource
status: distilled
created: 2026-10-22
author: amith
tags: [similarity, ml, fr-1]
requirements: [FR-1, FR-2]
---

# TF-IDF, cosine similarity and weighted scoring

- **TF-IDF**: term frequency × inverse document frequency; down-weights words common across the candidate set. We use smoothed idf: `ln((1+n)/(1+df)) + 1`.
- **Cosine similarity**: angle between two sparse vectors, range 0–1 for non-negative vectors.
- **Jaccard**: |A∩B| / |A∪B| for tag sets.
- **Weighted score**: combine signals with fixed weights that sum to 1 so scores stay in 0–1 and are explainable (return the per-signal breakdown).
- Up-weight the title (×3) and tags (×2) by repeating tokens.

Weights chosen in [[youtube-api-no-related-endpoint]] context are recorded in ADR-0003. Implementation: `src/ytmcp/similarity.py`. Ryan's shared scoring module should keep the same function names.
Related: [[fr-1-fr-2-discovery]].
