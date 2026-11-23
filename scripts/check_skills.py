"""Validate Agent Skill folders and required frontmatter."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
BRAIN = ROOT / "brain"
REQUIRED_SKILLS = {"brain-ingest", "brain-refine", "brain-query", "local-check", "video-to-playlist"}
EXAMPLE_CITATIONS = {"wikilink", "wikilinks", "note-a", "note-b"}


def frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", text, re.DOTALL)
    if not match:
        return {}
    values: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip()
    return values


def brain_targets() -> set[str]:
    return {
        path.stem
        for path in BRAIN.rglob("*.md")
        if path.name not in {"index.md", "log.md"}
    }


def main() -> int:
    errors: list[str] = []
    skill_files = sorted(SKILLS.glob("*/SKILL.md"))
    if not skill_files:
        errors.append("no skills/*/SKILL.md files found")
    found_skills = {path.parent.name for path in skill_files}
    missing_skills = REQUIRED_SKILLS - found_skills
    if missing_skills:
        errors.append(f"missing required skill(s): {', '.join(sorted(missing_skills))}")
    targets = brain_targets()
    for path in skill_files:
        text = path.read_text(encoding="utf-8")
        values = frontmatter(text)
        folder_name = path.parent.name
        if values.get("name") != folder_name:
            errors.append(f"{path}: name must be {folder_name!r}")
        if not values.get("description"):
            errors.append(f"{path}: description is required")
        citations = re.findall(r"\[\[([^]|#]+)(?:[#|][^]]+)?\]\]", text)
        real_citations = [citation for citation in citations if citation.strip() not in EXAMPLE_CITATIONS]
        if not real_citations:
            errors.append(f"{path}: must cite at least one brain note")
        for citation in real_citations:
            if Path(citation.strip()).stem not in targets:
                errors.append(f"{path}: cited brain note does not exist: [[{citation.strip()}]]")
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"Validated {len(skill_files)} skill(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())