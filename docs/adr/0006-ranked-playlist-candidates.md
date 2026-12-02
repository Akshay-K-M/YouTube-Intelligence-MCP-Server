# ADR-0006: Use ranked discovery results in playlist drafts

- Status: Accepted
- Date: 2026-12-01 · Author: Akshay
- Requirements: FR-1, FR-5, NFR-2, NFR-5, SK-1, TQ-3, TQ-6
- Brain notes: [[fr-5-ranked-playlist]], [[fr-1-fr-2-discovery]], [[youtube-quota-costs]]

## Context

FR-5 supports standalone topic requests and the video-to-playlist skill can start from a seed.
Previously the skill displayed related videos, while every draft used an independent topic search.

## Decision

The skill passes ranked video IDs into an optional FR-5 argument. FR-5 batches its own metadata
lookup, reserves runtime for eligible ranked videos in order, and searches by topic only if time
remains. A language range such as `en` includes regional variants. A draft requires at least one
eligible video. Preflight the maximum cost of the planned calls before searching or resolving IDs.

An explicit user approval still gates writes. During confirmation, retain the playlist ID and write
progress in the draft. A retry in the same server process checks whether the interrupted video is
already in that playlist, then resumes the remaining inserts.

## Consequences

- Top matches get first pick, so the playlist may come in under the time limit.
- The server checks that enough quota is available for a backup search, even if it skips that search.
- If adding a video fails, retry in the same server session. This works once YouTube has returned the playlist ID.
