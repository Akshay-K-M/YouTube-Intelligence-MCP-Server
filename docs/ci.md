# CI and local validation

GitHub Actions runs on pull requests and pushes to `main`.

## Required checks

1. Install the project and development dependencies.
2. Compile source and scripts.
3. Run Ruff correctness lint.
4. Validate every Agent Skill frontmatter block and folder name.
5. Validate brain note metadata and wikilinks.
6. Validate the traceability matrix has no unresolved placeholders.
7. Run the pytest unit and integration suite against fixture providers.
8. Run Gitleaks secret scanning.

## Local command

```bash
python3 scripts/run_checks.py
```

This includes the local server preflight. CI may skip server startup with:

```bash
python3 scripts/run_checks.py --skip-local-server
```

Live YouTube OAuth and network access are not required for CI.
