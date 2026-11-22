---
title: OAuth testing mode
type: resource
status: inbox
created: 2026-10-23
author: akshay
tags: [oauth, google, youtube]
requirements: [FR-5, TQ-4]
---

# OAuth testing mode

- Google OAuth in Testing mode allows only whitelisted test users to sign in. Refresh tokens expire after 7 days, so the app must handle reauthorisation.
- A Desktop app client fits because the MCP server runs on each user's machine. The redirect goes to a temporary localhost server, so no public URL is needed.
- With the authorization code flow with PKCE, the browser carries only a one-time code. The real token is exchanged directly with Google.
- The access token lasts about 1 hour and is sent to the YouTube API. The refresh token is long-lived and is sent only to Google's token endpoint.
- Minimum scope: `https://www.googleapis.com/auth/youtube`
- `client_secret.json` and `token.json` are gitignored and must never be committed.

Links: [[index]] · FR-5 · TQ-4 · issue #1.
