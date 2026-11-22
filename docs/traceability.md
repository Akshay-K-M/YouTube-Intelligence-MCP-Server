# Traceability matrix (Amith's rows)

Chain (SE-5): requirement → issue → PR → test → skill → brain note.
Use real GitHub issue and PR numbers; never leave unresolved placeholders in the final matrix.

| Requirement | Issue | PR | Tests | Skill | ADR | Brain note |
|---|---|---|---|---|---|---|
| FR-1 Similar videos | #25 | #26 | tests/test_discovery.py (fr1_*), test_mcp_server.py::test_fr1_via_mcp, test_similarity.py | video-to-playlist (SK-1) | ADR-0003, ADR-0004 | [[tfidf-cosine-similarity]], [[youtube-api-no-related-endpoint]] |
| FR-2 Similar channels | #29 | #30 | tests/test_discovery.py (fr2_*), test_mcp_server.py::test_fr2_via_mcp | — | ADR-0003 | [[fr-1-fr-2-discovery]] |
| MCP server bootstrap | #23 | #24 | tests/integration/test_mcp_bootstrap.py::test_mcp_bootstrap_over_stdio | — | ADR-0001 | [[mcp-protocol-basics]] |
| MCP server / tools / resources | #23 | #24 | tests/test_server_tools.py, tests/integration/test_mcp_bootstrap.py | — | ADR-0001 | [[mcp-protocol-basics]] |
| Provider interface (SE-6) | #23 | #24 | tests/test_providers.py, tests/integration/test_fr1_discovery.py | — | ADR-0002 | [[youtube-quota-costs]] |
| NFR-2 Quota awareness | #25 | #26 | tests/test_quota.py, tests/test_providers.py, tests/test_recommendations.py | — | ADR-0004 | [[youtube-quota-costs]] |
| NFR-4/5 Validation & untrusted metadata | #25 | #26 | tests/test_playlist.py, tests/test_server_tools.py | — | ADR-0005 | [[youtube-api-no-related-endpoint]] |
| SK-3 brain-ingest | #27 | #28 | scripts/check_brain.py, scripts/check_skills.py | brain-ingest | — | [[mcp-protocol-basics]] |
| SK-2/SK-4 local-check and brain-refine | #33 | #34 | tests/test_local_check.py, scripts/check_brain.py | local-check, brain-refine | — | [[mcp-protocol-basics]] |
| SK-5 brain-query | #9 | #8 | skill evaluation (TQ-7) recorded in docs/skill-evals.md | brain-query | — | [[fr-1-fr-2-discovery]] |
| OAuth/FR-5 | #1 | recorded in repository history | tests/test_oauth.py | video-to-playlist | — | [[oauth-testing-mode]] |
| FR-5 playlist creation | #1 | recorded in repository history | tests/test_playlist.py, tests/test_providers.py, tests/test_server_tools.py | video-to-playlist | — | [[oauth-testing-mode]] |
