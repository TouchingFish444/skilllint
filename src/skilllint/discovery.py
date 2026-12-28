"""File discovery for SKILL.md, AGENTS.md, and CLAUDE.md documents."""

from __future__ import annotations

import os
from pathlib import Path

from skilllint.models import DocKind

SKILL_FILENAME: str = "SKILL.md"
AGENT_GUIDE_NAMES: frozenset[str] = frozenset({"AGENTS.md", "CLAUDE.md"})
DEFAULT_IGNORE_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        ".tox",
        "dist",
        "build",
    }
)


def classify_file(path: Path) -> DocKind | None:
    """Return the document kind for *path*, or None if it is not an agent context file."""
    if path.name == SKILL_FILENAME:
        return "skill"
    if path.name in AGENT_GUIDE_NAMES:
        return "agent_guide"
    return None


def discover_files(
    root: Path,
    ignore_dirs: frozenset[str] = DEFAULT_IGNORE_DIRS,
) -> list[tuple[Path, DocKind]]:
    """Discover SKILL.md, AGENTS.md, and CLAUDE.md files under *root*.

    *root* may be either a directory (walked recursively while skipping
    *ignore_dirs*) or a single Markdown file.
    """
    resolved = root.resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"Path does not exist: {root}")

    if resolved.is_file():
        kind = classify_file(resolved)
        if kind is None:
            raise ValueError(
                f"Unsupported file '{resolved.name}': expected SKILL.md, AGENTS.md, or CLAUDE.md"
            )
        return [(resolved, kind)]

    found: list[tuple[Path, DocKind]] = []
    for current_root, dirs, files in os.walk(resolved):
        dirs[:] = sorted(d for d in dirs if d not in ignore_dirs)
        current_path = Path(current_root)
        for filename in sorted(files):
            candidate = current_path / filename
            kind = classify_file(candidate)
            if kind is not None:
                found.append((candidate, kind))

    found.sort(key=lambda item: item[0].relative_to(resolved).as_posix())
    return found


def collect_skill_resources(
    skill_file: Path,
    ignore_dirs: frozenset[str] = DEFAULT_IGNORE_DIRS,
) -> list[str]:
    """Return sorted POSIX relative paths of companion files in a skill directory."""
    skill_dir = skill_file.parent
    resources: list[str] = []
    for current_root, dirs, files in os.walk(skill_dir):
        dirs[:] = sorted(d for d in dirs if d not in ignore_dirs)
        current_path = Path(current_root)
        for filename in sorted(files):
            candidate = current_path / filename
            if candidate.resolve() == skill_file.resolve():
                continue
            resources.append(candidate.relative_to(skill_dir).as_posix())
    resources.sort()
    return resources
