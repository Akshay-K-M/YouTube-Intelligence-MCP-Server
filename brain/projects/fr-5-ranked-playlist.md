---
title: Ranked discovery in the FR-5 playlist workflow
type: project
status: distilled
created: 2026-12-01
author: Akshay
tags: [youtube, playlist, quota]
requirements: [FR-1, FR-5, NFR-2, NFR-5, SK-1, TQ-3, TQ-6]
---

# Ranked discovery in the FR-5 playlist workflow

A live rehearsal completed the preview and approval flow, but its similar-video results were shown
separately. The playlist search independently selected all of the approved items. Offline fixtures
also reproduced the exclusion of English variants, empty playlists, an early quota spend, and
duplicate creation after interrupted item inserts.

The new draft request can pass ranked video IDs from [[fr-1-fr-2-discovery]]. Fetch current public
metadata in one batch, preserve rank among eligible matches, and use a topic search to fill spare
runtime. Keep YouTube metadata untrusted and approve the exact draft before writing. Budget for all
planned read calls in advance using [[youtube-quota-costs]]. When the playlist ID is known, a retry
checks the interrupted item before writing it again. See ADR-0006 and
`tests/integration/test_fr5_playlist.py`.

## Demo follow-up

During a demo, I saw the ranked results reach the playlist tool. The assistant then used a
separate web search to replace one candidate. The skill gave the assistant a workflow, but it left
the source for finding videos open.

I updated `video-to-playlist` to use YouTube MCP for discovery. The skill reads the seed video's
metadata from the MCP resource and passes only ranked IDs from `find_similar_videos` to
`propose_playlist`. The draft tool handles any extra topic search. To check the fix in a fresh chat,
compare the ranked IDs with `candidate_video_ids` and check the trace for separate web searches.

Source: live project rehearsal, playlist service/provider review, and the repository's fixture tests.
See also [[youtube-api-no-related-endpoint]] and [[oauth-testing-mode]].
