# YouTube Intelligence MCP Server

## Local setup

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
```

## Validation

```bash
.venv/bin/python scripts/run_checks.py
```

To run the CI-equivalent checks without starting the server:

```bash
.venv/bin/python scripts/run_checks.py --skip-local-server
```

CI and local validation use MockProvider fixtures; live YouTube credentials are not required.

## Documentation

- Project requirements: `docs/srs.md`
- CI plan: `docs/ci.md`
- Tool schemas: `docs/tool-schemas.md`
- Traceability: `docs/traceability.md`
- Live demo: `docs/demo-script.md`

