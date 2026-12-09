---
title: OAuth testing mode
type: resource
status: distilled
created: 2026-10-23
author: akshay
tags: [oauth, google, youtube]
requirements: [FR-5, TQ-4]
---

# OAuth testing mode

## Google OAuth behavior

- External apps in Testing that request YouTube access are generally limited to listed test users. Google issues refresh tokens that expire after seven days in this mode. The basic identity-only exception does not apply to YouTube scopes. See [OAuth app states](https://developers.google.com/identity/protocols/oauth2/production-readiness/overview) and [refresh token expiration](https://developers.google.com/identity/protocols/oauth2#expiration).
- A desktop client can receive the authorization code on a temporary loopback listener without a public callback URL. With PKCE the app exchanges that code and its verifier at Google's token endpoint. See [desktop OAuth](https://developers.google.com/identity/protocols/oauth2/native-app).
- The app sends the access token to the YouTube API and uses the refresh token at Google's token endpoint. Use the returned `expires_in` value for the access token lifetime.

## Project configuration

- `src/youtube_mcp/oauth.py` requests `https://www.googleapis.com/auth/youtube` and starts a local callback listener on an available port. It refreshes expired credentials when a refresh token is available and raises `ReauthRequired` when Google rejects the refresh.
- Keep client credentials and tokens outside the repository. The code uses configured paths, and `.gitignore` covers `client_secret.json` and `token.json`.

## Needs verification

- Confirm the deployed OAuth client configuration and that the installed OAuth library sends an S256 PKCE challenge and verifier. [[stage-review-akshay]] reports PKCE, while the project delegates flow setup to the library.
- Verify the live Testing expiry and reauthorization flow. The offline tests simulate a refresh failure. The original note reported an access-token lifetime of about one hour. Confirm the lifetime from the token response if an operational estimate is needed.
- Verify least privilege across the full FR-5 workflow before calling the configured scope the minimum. [Playlist creation](https://developers.google.com/youtube/data/reference/rest/v3/playlists/insert#authorization-scopes) accepts multiple scopes.

Source: Original note from [PR #10](https://github.com/Akshay-K-M/YouTube-Intelligence-MCP-Server/pull/10), [OAuth implementation issue #1](https://github.com/Akshay-K-M/YouTube-Intelligence-MCP-Server/issues/1), project code and offline tests, and the Google documentation linked above.

Related: [[index]] · [[stage-review-akshay]] · [[ai-session-copilot-akshay]] · FR-5 · TQ-4.
