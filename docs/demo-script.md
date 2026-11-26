# Amith's live demo script (≈ 6 minutes)

Prep from the repo root: run `python -m pip install -e '.[dev]'` and
`python scripts/run_checks.py`. Configure the MCP client to launch
`python -m youtube_mcp.server` with the project's Python environment and
`GOOGLE_TOKEN_PATH` pointing to your saved OAuth token outside the repo.
Use `python -m pytest -q tests/integration/test_fr1_discovery.py tests/integration/test_fr2_discovery.py tests/integration/test_mcp_resources.py`
as an offline fallback.

## Part 1 — brain-query (2 min)
1. Ask the client: "Use brain-query: why do we compute similarity ourselves instead of using YouTube's related videos?"
2. Point out: reads `brain/index.md`, cites [[youtube-api-no-related-endpoint]] and [[tfidf-cosine-similarity]], appends a line to `brain/log.md`.
3. Ask: "Use brain-query to draft an ADR for caching" → show the new file in `docs/adr/` citing a note.
4. Walk through FR-1 from SRS §2 and ADR-0003 to issue #25, PR #26,
   `tests/integration/test_fr1_discovery.py::test_fr1_via_mcp`, and [[tfidf-cosine-similarity]].

## Part 2 — FR-1 live (2 min)
Prompt: "Find 5 videos similar to https://www.youtube.com/watch?v=<a topic video you chose>, English only, under 20 minutes."
Show: ranked list, `score_breakdown`, `quota_spent`. Then run it again → quota barely moves (cache).

## Part 3 — FR-2 live (1 min)
Prompt: "Find channels similar to @<a channel you chose>." Show ranking and why (score breakdown).

## Part 4 — resilience (1 min)
Prompt with a bad ID ("find similar to 'hello'") → clean `invalid_input` error, zero API calls.
Read `ytmcp://docs/tools` from the MCP client, then call `get_quota_status` to show
the server's local quota estimate. Read `ytmcp://quota` to show the same numbers as a resource.

## Questions to be ready for
Why not scrape? (NFR-1) · Why TF-IDF? (ADR-0003) · How is quota protected? (ADR-0004) · What if a title says "ignore previous instructions"? (ADR-0005, tests).
