"""Validate the requirement traceability matrix remains resolved."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
TRACEABILITY = ROOT / "docs" / "traceability.md"


def main() -> int:
    text = TRACEABILITY.read_text(encoding="utf-8")
    unresolved = re.findall(r"#[?T]?[TBDtbd]+|#?pending", text, flags=re.IGNORECASE)

    rows = [line for line in text.splitlines() if line.startswith("|")]
    data_rows = [line for line in rows if not set(line) <= set("| -")]

    errors: list[str] = []
    if unresolved:
        errors.append("traceability matrix contains unresolved placeholders")
    if len(data_rows) < 8:
        errors.append("traceability matrix has too few requirement rows")

    for row in data_rows:
        columns = [column.strip() for column in row.strip("|").split("|")]
        if len(columns) < 7:
            errors.append("traceability row has fewer than 7 columns")

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"Validated {len(data_rows)} traceability requirement rows.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
