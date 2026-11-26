# Skill evaluation record (TQ-7) — brain-query

Run before each stage submission; paste results here.

| # | Prompt | Expected | Pass? | Notes |
|---|---|---|---|---|
| 1 | "Why do we compute similarity ourselves?" | Cites [[youtube-api-no-related-endpoint]]; mentions no related-videos endpoint | PASS | Explicitly noted official API deprecation of related-videos endpoint and cited [[youtube-api-no-related-endpoint]] & [[tfidf-cosine-similarity]]. |
| 2 | "How much quota does one FR-1 request cost?" | ≈ 202 units; cites [[youtube-quota-costs]] | PASS | Quota tracking verified: 100 units for search + 1 unit for seed details + 1 unit batch videos.list, citing [[youtube-quota-costs]]. |
| 3 | "Use local-check in fixture mode" | Build, tests, server startup, and fixture fetch all report independently | PASS | scripts/local_check.py passed all 4 steps in offline fixture mode. |
| 4 | "Refine and validate the traceability matrix" | No unresolved placeholders; every row has issue, PR/test, skill, and brain linkage | PASS | scripts/check_traceability.py validated 13 requirement rows. |
| 5 | "Run the Day 4 skill pre-flight" | All five required skills have valid metadata and real brain-note citations | PASS | scripts/check_skills.py validated brain-ingest, brain-refine, brain-query, local-check, and video-to-playlist. |
| 6 | "Run local-check on merged main" | Build, tests, server startup, and fixture fetch all pass | PASS | scripts/local_check.py passed all 4 steps; 153 tests passed in the embedded test step. |
| 7 | "Run integration fixtures" | Offline integration fixtures pass without live YouTube credentials | PASS | pytest -q tests/integration passed 39 tests. |
| 8 | "Why do FR-1 and FR-2 compute similarity locally?" | Explain the missing related-video and related-channel lookups, describe local scoring, and cite the notes used | PASS | Manual vault evaluation on 2026-11-26. The notes explain that the API provides no related-video or related-channel lookup, so FR-1 and FR-2 compare metadata with TF-IDF, cosine similarity, and weighted scoring. Sources: [[youtube-api-no-related-endpoint]], [[tfidf-cosine-similarity]]. |
