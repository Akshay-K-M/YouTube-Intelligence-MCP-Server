# Software Requirements Specification — YouTube Video Intelligence MCP Server

Version 0.2 · Owner: Amith (initial draft Day 1, finalised Day 4) · Brain: [[youtube-api-no-related-endpoint]], [[mcp-protocol-basics]]

## 1. Purpose and scope
An MCP server that lets an AI client (Claude, ChatGPT, Gemini) discover, analyse and curate YouTube
videos for an authorised user via the **official YouTube Data API v3 only**. It exposes tools,
resources and Agent Skills. It cuts algorithmic noise by filtering on objective metadata.

## 2. Functional requirements (FR)
| ID | Requirement | Owner | Status |
|----|-------------|-------|--------|
| FR-1 | Given a video URL/ID, return a ranked list of similar videos (similarity computed locally: TF-IDF + cosine + weighted scoring). | Amith | Implemented |
| FR-2 | Given a channel URL/handle/ID, return a ranked list of similar channels. | Amith | Implemented |
| FR-3 | Recommend videos from the authorised user's likes, subscriptions, playlists. | Ryan | In progress |
| FR-4 | Engagement analysis: top channels/categories, trends, duration preferences, period comparison. | Ryan | In progress |
| FR-5 | Natural-language playlist request (topic, total duration, max video length, language); show result; create in YouTube **only after explicit confirmation**. | Akshay | In progress |

Acceptance criteria for FR-1/FR-2:
- AC-1: Accepts URL, handle or ID; malformed input returns a clear `invalid_input` error and makes **zero** API calls.
- AC-2: Results are sorted by descending score, exclude the seed, and include a score breakdown.
- AC-3: Optional filters: `language`, `max_duration_minutes` (FR-1).
- AC-4: Private/deleted/unknown resources return `not_found`; missing tags degrade gracefully.
- AC-5: A single request spends at most 2 × `search.list` (200 units) plus batched list calls.

## 3. Non-functional requirements (NFR)
| ID | Requirement |
|----|-------------|
| NFR-1 | Official YouTube Data API v3 only; no scraping or unofficial endpoints. |
| NFR-2 | Quota: default 10,000 units/day. Track cost per request; reject a request that would exceed the remaining budget **before** any API call. Cache with TTL. |
| NFR-3 | Security: OAuth with minimum scopes; secrets never in the repo; API key sent in a header, never logged or put in a URL. |
| NFR-4 | Input validation on every tool parameter (length, format, range). |
| NFR-5 | Prompt-injection resistance: video/channel metadata is untrusted data and can never bypass user confirmation (FR-5). |
| NFR-6 | Privacy: no real user data in fixtures or logs. |
| NFR-7 | Testability: all YouTube access behind a provider interface; CI runs on fixtures/mocks, not the live API. |
| NFR-8 | Reliability: typed errors for quotaExceeded, rate limiting, expired tokens, youtubeSignupRequired. |
| NFR-9 | Performance: a discovery request (cached provider) responds in < 3 s excluding network latency. |
| NFR-10 | Maintainability: Python ≥ 3.10, lint-clean, unit-tested modules, ADRs for significant decisions. |
| NFR-11 | OAuth refresh tokens in Testing mode expire after 7 days; design for re-authorisation. |

## 4. Skill requirements (SK)
| ID | Skill | Requirement | Owner |
|----|-------|-------------|-------|
| SK-1 | `video-to-playlist` | Summarise a video → find similar (FR-1) → propose playlist and ask to confirm → create (FR-5) → short analysis. | Akshay / Ryan |
| SK-2 | `local-check` | Build, run tests, start local server, invoke one read-only fetch, report pass/fail per step. | Anurag |
| SK-3 | `brain-ingest` | Add new material/summaries to the brain. | Anurag |
| SK-4 | `brain-refine` | Move notes into PARA, merge duplicates, fix links. | Anurag |
| SK-5 | `brain-query` | Answer questions from the brain and draft documents (SRS, ADRs); every answer cites notes; log each run. | Amith |
All skills: valid `SKILL.md` (frontmatter `name` + `description`, name = folder name) and cite ≥ 1 brain note (SB-3).

## 5. MCP interface (summary — see docs/tool-schemas.md)
Tools: `find_similar_videos` (FR-1), `find_similar_channels` (FR-2), `get_quota_status`.
Resources: `ytmcp://docs/tools`, `ytmcp://docs/srs`, `ytmcp://quota`, `ytmcp://video/{id}`, `ytmcp://channel/{id}`.

## 6. Constraints
- YouTube has no watch-history, related-videos or related-channels endpoint → similarity is derived from metadata ([[youtube-api-no-related-endpoint]], ADR-0003).
- A Google account without a YouTube channel cannot create playlists → handle `youtubeSignupRequired`.

## 7. Traceability
See docs/traceability.md (requirement → issue → PR → test → skill → brain note).

## 8. Change log
- 0.1 (Day 1): initial FR/NFR/SK draft.
- 0.2 (Day 4): acceptance criteria, NFR-9..11, ADR links, traceability links.
