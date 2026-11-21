"""Validate PARA note metadata and Obsidian wikilinks."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BRAIN = ROOT / "brain"
NOTE_DIRS = ("inbox", "projects", "areas", "resources", "archive")
REQUIRED = ("title", "type", "status", "created", "author", "tags", "requirements")
STATUSES = {"inbox", "active", "distilled", "archived"}


def parse_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", text, re.DOTALL)
    if not match:
        return {}
    values: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip()
    return values


def note_targets() -> set[str]:
    targets = {"index", "log"}
    for directory in NOTE_DIRS:
        targets.update(path.stem for path in (BRAIN / directory).glob("*.md"))
    return targets


def main() -> int:
    errors: list[str] = []
    targets = note_targets()
    for directory in NOTE_DIRS:
        for path in sorted((BRAIN / directory).glob("*.md")):
            text = path.read_text(encoding="utf-8")
            metadata = parse_frontmatter(text)
            missing = [key for key in REQUIRED if key not in metadata]
            if missing:
                errors.append(f"{path}: missing frontmatter: {', '.join(missing)}")
            if metadata.get("status") not in STATUSES:
                errors.append(f"{path}: invalid status")
            if metadata.get("created") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", metadata["created"]):
                errors.append(f"{path}: created must be YYYY-MM-DD")
            for target in re.findall(r"\[\[([^]|#]+)(?:[#|][^]]+)?\]\]", text):
                if Path(target.strip()).stem not in targets:
                    errors.append(f"{path}: broken wikilink [[{target.strip()}]]")
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    count = sum(len(list((BRAIN / directory).glob("*.md"))) for directory in NOTE_DIRS)
    print(f"Validated {count} brain note(s) and their wikilinks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())