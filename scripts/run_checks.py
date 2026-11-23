"""Run the repository's build, lint, test, skill, and traceability checks."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def command(name: str, argv: list[str]) -> tuple[str, bool, str]:
    result = subprocess.run(argv, cwd=ROOT, text=True, capture_output=True)
    output = (result.stdout + result.stderr).strip()
    return name, result.returncode == 0, output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-local-server", action="store_true")
    args = parser.parse_args()

    python = sys.executable
    checks = [
        command("compile", [python, "-m", "compileall", "-q", "src", "scripts"]),
        command("lint", [python, "-m", "ruff", "check", "src", "scripts", "tests"]),
        command("skills", [python, "scripts/check_skills.py"]),
        command("brain", [python, "scripts/check_brain.py"]),
        command("traceability", [python, "scripts/check_traceability.py"]),
        command("tests", [python, "-m", "pytest", "-q"]),
    ]
    if not args.skip_local_server:
        checks.append(command("local-check", [python, "scripts/local_check.py"]))

    failed = False
    for name, passed, output in checks:
        print(f"{'PASS' if passed else 'FAIL'} | {name}")
        if output:
            print(output)
        if not passed:
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
