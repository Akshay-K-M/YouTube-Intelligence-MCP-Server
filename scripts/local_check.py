"""Offline local pre-flight for the YouTube Intelligence MCP Server."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def run_command(name: str, command: list[str], timeout: int = 120) -> dict:
    started = time.monotonic()
    try:
        completed = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        status = "PASS" if completed.returncode == 0 else "FAIL"
        detail = (completed.stdout + completed.stderr).strip()
    except subprocess.TimeoutExpired as error:
        status = "FAIL"
        detail = f"Timed out after {timeout}s: {error}"
    return {
        "name": name,
        "status": status,
        "duration_seconds": round(time.monotonic() - started, 2),
        "detail": detail,
    }


def check_server(timeout: float = 2.0) -> dict:
    started = time.monotonic()
    process = None
    detail = ""
    try:
        env = os.environ.copy()
        env["YT_PROVIDER"] = "fixture"
        process = subprocess.Popen(
            [sys.executable, "-m", "youtube_mcp.server"],
            cwd=ROOT,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        time.sleep(timeout)
        if process.poll() is not None:
            stdout, stderr = process.communicate(timeout=1)
            detail = (stdout + stderr).strip()
            status = "FAIL"
        else:
            status = "PASS"
            detail = "Server process started and remained running."
    except Exception as error:
        status = "FAIL"
        detail = str(error)
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)
    return {
        "name": "Start local server",
        "status": status,
        "duration_seconds": round(time.monotonic() - started, 2),
        "detail": detail,
    }


def check_readonly_fetch() -> dict:
    started = time.monotonic()
    try:
        from youtube_mcp.providers.mock_provider import MockProvider

        provider = MockProvider()
        results = provider.search_videos("python", max_results=3)
        if not results:
            raise RuntimeError("Fixture fetch returned no results")
        status = "PASS"
        detail = f"Fixture search returned {len(results)} read-only result(s)."
    except Exception as error:
        status = "FAIL"
        detail = str(error)
    return {
        "name": "Read-only fixture fetch",
        "status": status,
        "duration_seconds": round(time.monotonic() - started, 2),
        "detail": detail,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("fixture",), default="fixture")
    args = parser.parse_args()

    os.environ["YT_PROVIDER"] = args.provider
    checks = [
        run_command("Build", [sys.executable, "-m", "compileall", "-q", "src", "scripts"]),
        run_command("Automated tests", [sys.executable, "-m", "pytest", "-q"], timeout=300),
        check_server(),
        check_readonly_fetch(),
    ]

    print("local-check")
    for check in checks:
        print(f"{check['status']:4} | {check['name']} | {check['duration_seconds']}s")
        if check["detail"]:
            print(f"      {check['detail']}")

    return 0 if all(check["status"] == "PASS" for check in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
