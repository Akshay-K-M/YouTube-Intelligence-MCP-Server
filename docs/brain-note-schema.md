# Brain Note Schema

Every note under `brain/inbox/`, `brain/projects/`, `brain/areas/`, and `brain/resources/` uses YAML frontmatter with these required fields:

```yaml
---
title: A concise note title
type: resource | project | area | review | ai-session | reference
status: inbox | active | distilled | archived
created: YYYY-MM-DD
author: name
tags: [lowercase, searchable]
requirements: [SB-1]
---
```

Notes should include a Markdown heading, a source or provenance statement, and at least one relevant `[[wikilink]]` when a related note exists. Requirement identifiers connect the note to the SRS and traceability matrix.

`brain/index.md` is the vault entry point and `brain/log.md` records ingest, refinement, query, and validation runs. These two operational files are exempt from frontmatter requirements.

The validator checks required metadata, ISO dates, allowed PARA status values, and that every wikilink resolves to a note in the vault.