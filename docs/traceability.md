# Traceability matrix (Amith's rows)

Chain (SE-5): requirement → issue → PR → test → skill → brain note.
Replace `#TBD` with real GitHub issue/PR numbers when you open them (never leave placeholders at the final review).

| Requirement | Issue | PR | Tests | Skill | ADR | Brain note |
|---|---|---|---|---|---|---|
| FR-1 Similar videos | #25 | #26 | tests/test_discovery.py (fr1_*), test_mcp_server.py::test_fr1_via_mcp, test_similarity.py | video-to-playlist (SK-1) | ADR-0003, ADR-0004 | [[tfidf-cosine-similarity]], [[youtube-api-no-related-endpoint]] |
| FR-2 Similar channels | #29 | #30 | tests/test_discovery.py (fr2_*), test_mcp_server.py::test_fr2_via_mcp | — | ADR-0003 | [[fr-1-fr-2-discovery]] |
| MCP server bootstrap | #23 | #24 | tests/integration/test_mcp_bootstrap.py::test_mcp_bootstrap_over_stdio | — | ADR-0001 | [[mcp-protocol-basics]] |
| MCP server / tools / resources | #TBD | #TBD | tests/test_mcp_server.py | — | ADR-0001 | [[mcp-protocol-basics]] |
| Provider interface (SE-6) | #TBD | #TBD | tests/test_youtube_api_provider.py | — | ADR-0002 | [[youtube-quota-costs]] |
| NFR-2 Quota awareness | #TBD | #TBD | test_youtube_api_provider.py::test_budget_rejected_before_any_http_call, test_discovery.py::test_cache_saves_quota | — | ADR-0004 | [[youtube-quota-costs]] |
| NFR-4/5 Validation & untrusted metadata | #TBD | #TBD | test_ids_durations.py, test_discovery.py::test_prompt_injection_text_is_sanitised | — | ADR-0005 | [[youtube-api-no-related-endpoint]] |
| SK-5 brain-query | #9 | #8 | skill evaluation (TQ-7) recorded in docs/skill-evals.md | brain-query | — | [[fr-1-fr-2-discovery]] |
| OAuth/FR-5 | #1 | pending | tests/test_oauth.py | video-to-playlist | — | [[oauth-testing-mode]] |
| FR-5 playlist creation | #1 | pending | tests/test_playlist.py, tests/test_providers.py, tests/test_server_tools.py | video-to-playlist | — | [[oauth-testing-mode]] |
