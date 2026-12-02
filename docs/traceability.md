# Traceability matrix

Chain (SE-5): requirement → issue → PR → test → skill → brain note.
Use real GitHub issue and PR numbers; never leave unresolved placeholders in the final matrix.

| Requirement | Issue | PR | Tests | Skill | ADR | Brain note |
|---|---|---|---|---|---|---|
| FR-1 Similar videos | #25 | #26 | tests/integration/test_fr1_discovery.py, tests/test_similarity.py | video-to-playlist (SK-1) | ADR-0003, ADR-0004 | [[tfidf-cosine-similarity]], [[youtube-api-no-related-endpoint]] |
| FR-2 Similar channels | #29 | #30 | tests/integration/test_fr2_discovery.py | — | ADR-0003 | [[fr-1-fr-2-discovery]] |
| FR-3 Recommendations | #35 | #22, #36 | tests/test_recommendations.py | — | ADR-0003, ADR-0004 | [[ryan-fr3-fr4]] |
| FR-4 Engagement analytics | #14 | #20, #36 | tests/test_engagement.py, tests/integration/test_engagement_pipeline.py | — | ADR-0004 | [[ryan-fr3-fr4]] |
| NFR-2 / TQ-6 Quota pre-check | #4 | #7 | tests/test_quota.py, tests/test_recommendations.py::test_rejected_before_any_call_when_budget_too_small | — | ADR-0004 | [[youtube-quota-costs]], [[ryan-fr3-fr4]] |
| FR-3/FR-4 Pydantic schemas | #2 | #5 | tests/test_engagement.py, tests/test_recommendations.py | — | — | [[ryan-fr3-fr4]] |
| Similarity engine | #12 | #13 | tests/test_similarity.py | — | ADR-0003 | [[tfidf-cosine-similarity]], [[ryan-fr3-fr4]] |
| MCP server bootstrap | #23 | #24 | tests/integration/test_mcp_bootstrap.py::test_mcp_bootstrap_over_stdio | — | ADR-0001 | [[mcp-protocol-basics]] |
| MCP resources and quota reporting | #43 | #44 | tests/integration/test_mcp_resources.py | — | ADR-0001, ADR-0004 | [[mcp-protocol-basics]], [[youtube-quota-costs]] |
| Provider interface (SE-6) | #6 | #11 | tests/test_providers.py, tests/integration/test_fr1_discovery.py | — | ADR-0002 | [[youtube-quota-costs]] |
| NFR-2 Quota awareness | #25, #29 | #26, #30 | tests/test_quota.py, tests/integration/test_fr1_discovery.py, tests/integration/test_fr2_discovery.py | — | ADR-0004 | [[youtube-quota-costs]] |
| NFR-4/5 Validation & untrusted metadata | #25, #29 | #26, #30 | tests/integration/test_fr1_discovery.py, tests/integration/test_fr2_discovery.py, tests/test_playlist.py, tests/test_server_tools.py | — | ADR-0005 | [[youtube-api-no-related-endpoint]] |
| SK-3 brain-ingest | #27 | #28 | scripts/check_brain.py, scripts/check_skills.py | brain-ingest | — | [[mcp-protocol-basics]] |
| SK-2/SK-4 local-check and brain-refine | #33 | #34 | tests/test_local_check.py, scripts/check_brain.py | local-check, brain-refine | — | [[mcp-protocol-basics]] |
| SK-5 brain-query | #9 | #8 | skill evaluation (TQ-7) recorded in docs/skill-evals.md | brain-query | — | [[fr-1-fr-2-discovery]] |
| OAuth/FR-5 | #1 | #3, #10 | tests/test_oauth.py | video-to-playlist | — | [[oauth-testing-mode]] |
| FR-5 playlist creation | #1 | #16, #19 | tests/test_playlist.py, tests/test_providers.py, tests/test_server_tools.py, tests/integration/test_fr5_playlist.py | video-to-playlist | ADR-0006 | [[oauth-testing-mode]], [[fr-5-ranked-playlist]] |
