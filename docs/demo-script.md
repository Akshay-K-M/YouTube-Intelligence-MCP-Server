# Amith's live demo script (≈ 6 minutes)

Prep (the day before): `pip install -e ".[dev]"`, `pytest -q` green, set `YOUTUBE_API_KEY` in the shell
(never in a file), connect the server to your AI client (see AMITH_GUIDE.md §Connect a client).
Have a fixture-mode fallback ready: `YT_PROVIDER=fixture`.

## Part 1 — brain-query (2 min)
1. Ask the client: "Use brain-query: why do we compute similarity ourselves instead of using YouTube's related videos?"
2. Point out: reads `brain/index.md`, cites [[youtube-api-no-related-endpoint]] and [[tfidf-cosine-similarity]], appends a line to `brain/log.md`.
3. Ask: "Use brain-query to draft an ADR for caching" → show the new file in `docs/adr/` citing a note.
4. Walk one requirement end to end: FR-1 → SRS §2 → ADR-0003 → `src/ytmcp/discovery.py` → `tests/test_discovery.py` → [[tfidf-cosine-similarity]] (SB-3, SE-5).

## Part 2 — FR-1 live (2 min)
Prompt: "Find 5 videos similar to https://www.youtube.com/watch?v=<a topic video you chose>, English only, under 20 minutes."
Show: ranked list, `score_breakdown`, `quota_spent`. Then run it again → quota barely moves (cache).

## Part 3 — FR-2 live (1 min)
Prompt: "Find channels similar to @<a channel you chose>." Show ranking and why (score breakdown).

## Part 4 — resilience (1 min)
Prompt with a bad ID ("find similar to 'hello'") → clean `invalid_input` error, zero API calls.
Ask `get_quota_status`.

## Questions to be ready for
Why not scrape? (NFR-1) · Why TF-IDF? (ADR-0003) · How is quota protected? (ADR-0004) · What if a title says "ignore previous instructions"? (ADR-0005, tests).
