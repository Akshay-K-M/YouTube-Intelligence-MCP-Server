# ADR-0005: Treat YouTube metadata as untrusted input

- Status: Accepted
- Date: 2026-10-22 · Author: Amith
- Requirements: NFR-4, NFR-5
- Brain notes: [[youtube-api-no-related-endpoint]]

## Context
Titles and descriptions are written by arbitrary third parties and flow into an AI client's context, so they can contain prompt-injection text.

## Decision
Strip control characters, collapse whitespace and truncate every text field returned; attach a notice that the content is untrusted; never let metadata influence confirmation logic; validate all tool parameters by strict format and range.

## Consequences
+ Reduces injection surface. − Sanitising does not make hostile text safe; client-side confirmation for write actions (FR-5) remains the real control.
