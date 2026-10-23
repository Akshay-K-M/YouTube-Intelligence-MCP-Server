# Skill evaluation record (TQ-7) — brain-query

Run before each stage submission; paste results here.

| # | Prompt | Expected | Pass? | Notes |
|---|---|---|---|---|
| 1 | "Why do we compute similarity ourselves?" | Cites [[youtube-api-no-related-endpoint]]; mentions no related-videos endpoint | PASS | Explicitly noted official API deprecation of related-videos endpoint and cited [[youtube-api-no-related-endpoint]] & [[tfidf-cosine-similarity]]. |
| 2 | "How much quota does one FR-1 request cost?" | ≈ 202 units; cites [[youtube-quota-costs]] | PASS | Quota tracking verified: 100 units for search + 1 unit for seed details + 1 unit batch videos.list, citing [[youtube-quota-costs]]. |
