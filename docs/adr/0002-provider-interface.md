# ADR-0002: Isolate YouTube behind a provider interface

- Status: Accepted
- Date: 2026-10-22 · Author: Amith
- Requirements: SE-6, NFR-7, TQ-5
- Brain notes: [[mcp-protocol-basics]], [[youtube-quota-costs]]

## Context
CI must not hit the live API (10,000 units/day). Discovery logic must be testable and reusable by teammates' modules.

## Decision
Define a `YouTubeProvider` Protocol (`providers/base.py`) with three implementations: `YouTubeApiProvider` (live), `FixtureProvider` (offline JSON), and `CachedProvider` (TTL decorator). Business logic depends only on the Protocol.

## Consequences
+ Fast deterministic tests, quota savings, easy to swap. − Teammates' OAuth wrapper must keep the same method signatures.
