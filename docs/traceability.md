# Traceability matrix

Chain (SE-5): requirement → issue → PR → test → skill → brain note.
Replace `#TBD` with real GitHub issue/PR numbers when you open them (never leave placeholders at the final review).

| Requirement | Issue | PR | Tests | Skill | ADR | Brain note |
|---|---|---|---|---|---|---|
| FR-1 Similar videos | #25 | #26 | tests/test_discovery.py (fr1_*), test_mcp_server.py::test_fr1_via_mcp, test_similarity.py | video-to-playlist (SK-1) | ADR-0003, ADR-0004 | [[tfidf-cosine-similarity]], [[youtube-api-no-related-endpoint]] |
| FR-2 Similar channels | #29 | #30 | tests/test_discovery.py (fr2_*), test_mcp_server.py::test_fr2_via_mcp | — | ADR-0003 | [[fr-1-fr-2-discovery]] |
| FR-3 Recommendations | #35 | #22, #36 | tests/test_recommendations.py | — | ADR-0003, ADR-0004 | [[ryan-fr3-fr4]] |
| FR-4 Engagement analytics | #14 | #20, #36 | tests/test_engagement.py, tests/integration/test_engagement_pipeline.py | — | ADR-0004 | [[ryan-fr3-fr4]] |
| NFR-2 / TQ-6 Quota pre-check | #4 | #7 | tests/test_quota.py, tests/test_recommendations.py::test_rejected_before_any_call_when_budget_too_small | — | ADR-0004 | [[youtube-quota-costs]], [[ryan-fr3-fr4]] |
| FR-3/FR-4 Pydantic schemas | #2 | #5 | tests/test_engagement.py, tests/test_recommendations.py | — | — | [[ryan-fr3-fr4]] |
| Similarity engine | #12 | #13 | tests/test_similarity.py | — | ADR-0003 | [[tfidf-cosine-similarity]], [[ryan-fr3-fr4]] |
| MCP server bootstrap | #23 | #24 | tests/integration/test_mcp_bootstrap.py::test_mcp_bootstrap_over_stdio | — | ADR-0001 | [[mcp-protocol-basics]] |
| MCP server / tools / resources | #TBD | #TBD | tests/test_mcp_server.py | — | ADR-0001 | [[mcp-protocol-basics]] |
| Provider interface (SE-6) | #TBD | #TBD | tests/test_youtube_api_provider.py | — | ADR-0002 | [[youtube-quota-costs]] |
| NFR-2 Quota awareness | #TBD | #TBD | test_youtube_api_provider.py::test_budget_rejected_before_any_http_call, test_discovery.py::test_cache_saves_quota | — | ADR-0004 | [[youtube-quota-costs]] |
| NFR-4/5 Validation & untrusted metadata | #TBD | #TBD | test_ids_durations.py, test_discovery.py::test_prompt_injection_text_is_sanitised | — | ADR-0005 | [[youtube-api-no-related-endpoint]] |
| SK-5 brain-query | #9 | #8 | skill evaluation (TQ-7) recorded in docs/skill-evals.md | brain-query | — | [[fr-1-fr-2-discovery]] |
| OAuth/FR-5 | #1 | pending | tests/test_oauth.py | video-to-playlist | — | [[oauth-testing-mode]] |
| FR-5 playlist creation | #1 | pending | tests/test_playlist.py, tests/test_providers.py, tests/test_server_tools.py | video-to-playlist | — | [[oauth-testing-mode]] |
