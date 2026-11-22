# Stage 3 defect log

| Defect | Regression | Resolution |
|---|---|---|
| Test import used `src.youtube_mcp`, which fails after package installation | tests/test_similarity.py | Import `youtube_mcp` from the installed package |
| Gitleaks lacked pull-request read permission | `.github/workflows/ci.yml` | Add `pull-requests: read` |
| Shallow checkout hid the Gitleaks base revision | `.github/workflows/ci.yml` | Set `fetch-depth: 0` |
| `scripts` was not importable by pytest in CI | scripts/__init__.py, pyproject.toml | Add package marker and repository root to pytest pythonpath |
| Local server process was treated as failed by EOF stdin | scripts/local_check.py | Keep stdin open and accept an alive process |
| Traceability retained `TBD` and `pending` rows | scripts/check_traceability.py | Reject unresolved matrix placeholders |
