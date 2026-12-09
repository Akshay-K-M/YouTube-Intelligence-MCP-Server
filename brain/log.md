## [2026-10-23] TQ-7 Skill Evaluation Run: brain-query
- **Evaluator:** K Sai Amith
- **Skill:** skills/brain-query (SK-5)
- **Runs Executed:**
  - Test 1 (Similarity Context): PASSED — Cited [[youtube-api-no-related-endpoint]] and [[tfidf-cosine-similarity]].
  - Test 2 (Quota Estimation): PASSED — Cited [[youtube-quota-costs]].

## [2026-11-21] Stage 1 foundation ingest and validation
- **Issue:** #27
- **Owner:** Anurag
- **Corpus:** Existing 10+ brain notes reviewed as the initial ingest corpus.
- **Workflow:** Added the brain-ingest workflow and documented the local-check design.
- **Validation:** Added skill frontmatter, brain schema, and wikilink checks.

## [2026-11-21] Stage 2 brain-refine and local-check implementation
- **Issue:** #33
- **Owner:** Anurag
- **Workflow:** Added `brain-refine` and v1 `local-check` offline workflows.
- **Validation:** Extended brain metadata/link checks and added CI lint/build quality gates.

## [2026-11-22] FR-3/FR-4 brain note and traceability update
- **Issues:** #35 (FR-3), #14 (FR-4), #4 (NFR-2/TQ-6), #2 (schemas), #12 (similarity)
- **PRs:** #22, #36 (FR-3 tools); #20, #36 (FR-4 analytics); #7 (quota); #5 (schemas); #13 (similarity)
- **Owner:** Ryan
- **Note:** Added [[ryan-fr3-fr4]] with implementation summary, quota behaviour, structured errors, ADR links, and test references.
- **Docs:** Updated `docs/traceability.md` (5 new rows), `docs/srs.md` (FR-3/FR-4 → Implemented, acceptance criteria), `docs/tool-schemas.md` (get_video_recommendations, get_engagement_report).

## [2026-11-23] Day 4 capabilities and TQ validation
- **Owner:** Anurag
- **Local-check:** PASS — build, 153 tests, server startup, and read-only fixture fetch.
- **Integration fixtures:** PASS — 39 tests under `tests/integration`.
- **Skill pre-flight:** PASS — 5 skills with valid metadata and real brain-note citations.
- **Repository checks:** PASS — 17 brain notes and 18 traceability rows validated.

## [2026-11-26] Amith's discovery references and brain-query evaluation
- Updated the issue, PR, code, and test references in [[fr-1-fr-2-discovery]].
- 2026-11-26 query: "Why do FR-1 and FR-2 compute similarity locally?" -> [[youtube-api-no-related-endpoint]], [[tfidf-cosine-similarity]]
- **Result:** PASS (SK-5, TQ-7). Recorded the manual evaluation in `docs/skill-evals.md`.

- 2026-12-01 query: "How can FR-5 reuse discovery without losing playlist constraints or exceeding quota?" -> [[fr-1-fr-2-discovery]], [[youtube-api-no-related-endpoint]], [[youtube-quota-costs]]
- 2026-12-01 ingest: [[fr-5-ranked-playlist]] from the live FR-5 rehearsal and offline regression tests.
- 2026-12-01 update: [[fr-5-ranked-playlist]] records the Git demo's extra web search and the MCP-only skill fix.

## [2026-12-09] OAuth inbox refinement
- **Issue:** #51. Moved [[oauth-testing-mode]] to Resources and set its status to distilled, preserving FR-5, TQ-4, issue #1, and PR #10 provenance.
- Updated the index and added backlinks to [[stage-review-akshay]] and [[ai-session-copilot-akshay]]. Existing OAuth wikilinks resolved and retain the same target.
- Documented Google's Testing rules and flagged live reauthorization, deployed PKCE, observed token lifetime, and least-privilege scope for verification.
