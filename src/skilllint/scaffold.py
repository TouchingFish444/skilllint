"""Scaffolding helpers for creating compliant SKILL.md and AGENTS.md files."""

from __future__ import annotations

import re
from pathlib import Path

_SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def init_skill(
    target_dir: Path,
    name: str,
    description: str | None = None,
    force: bool = False,
) -> Path:
    """Create a compliant ``<target_dir>/<name>/SKILL.md`` scaffold."""
    clean_name = name.strip()
    if not clean_name or len(clean_name) > 64 or not _SKILL_NAME_RE.match(clean_name):
        raise ValueError(
            f"Invalid skill name '{name}': use lowercase kebab-case (a-z, 0-9, hyphens)"
        )

    skill_desc = (
        description.strip()
        if description and description.strip()
        else f"Use when working on {clean_name.replace('-', ' ')} tasks."
    )

    skill_file = target_dir / clean_name / "SKILL.md"
    if skill_file.exists() and not force:
        raise FileExistsError(f"File already exists: {skill_file}")

    skill_file.parent.mkdir(parents=True, exist_ok=True)
    title = " ".join(part.capitalize() for part in clean_name.split("-"))
    content = (
        "---\n"
        f"name: {clean_name}\n"
        f"description: {skill_desc}\n"
        "---\n\n"
        f"# {title}\n\n"
        "## When to Use\n\n"
        f"- Apply this skill for {clean_name.replace('-', ' ')} workflows.\n\n"
        "## Workflow\n\n"
        "1. Inspect the relevant repository files and constraints.\n"
        "2. Execute the task step by step with minimal, verifiable changes.\n"
        "3. Run automated checks before reporting completion.\n"
    )
    skill_file.write_text(content, encoding="utf-8")
    return skill_file


def init_agents(
    target_path: Path,
    project_name: str | None = None,
    force: bool = False,
) -> Path:
    """Create a compliant ``AGENTS.md`` scaffold at *target_path*."""
    if target_path.suffix.lower() == ".md":
        output_file = target_path
    else:
        output_file = target_path / "AGENTS.md"

    if output_file.exists() and not force:
        raise FileExistsError(f"File already exists: {output_file}")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    proj = (
        project_name.strip()
        if project_name and project_name.strip()
        else output_file.parent.resolve().name or "project"
    )
    content = (
        f"# AGENTS.md — {proj}\n\n"
        "## Project Overview\n\n"
        f"Brief description of `{proj}`, its core responsibilities, and architecture.\n\n"
        "## Commands\n\n"
        "```bash\n"
        "# Install dependencies\n"
        "uv sync\n\n"
        "# Run tests and quality checks\n"
        "uv run pytest\n"
        "uv run ruff check .\n"
        "```\n\n"
        "## Coding Guidelines\n\n"
        "- Keep changes focused, modular, and covered by automated tests.\n"
        "- Never commit virtual environments, caches, local absolute paths, or secrets.\n"
    )
    output_file.write_text(content, encoding="utf-8")
    return output_file
