"""Core data models for skilllint."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

DocKind = Literal["skill", "agent_guide"]
Severity = Literal["error", "warning"]


@dataclass(frozen=True)
class LinkRef:
    """A Markdown link target found in a document."""

    target: str
    line: int


@dataclass(frozen=True)
class Document:
    """Parsed representation of a SKILL.md, AGENTS.md, or CLAUDE.md file."""

    path: Path
    rel_path: str
    kind: DocKind
    raw_text: str
    body: str
    body_start_line: int
    has_frontmatter: bool
    frontmatter: dict[str, Any] | None = None
    frontmatter_error: str | None = None
    links: list[LinkRef] = field(default_factory=list)
    resource_files: list[str] = field(default_factory=list)

    @property
    def skill_name(self) -> str | None:
        """Return the trimmed frontmatter 'name' when it is a non-empty string."""
        if not self.frontmatter:
            return None
        value = self.frontmatter.get("name")
        if isinstance(value, str) and value.strip():
            return value.strip()
        return None

    @property
    def description(self) -> str | None:
        """Return the trimmed frontmatter 'description' when it is a non-empty string."""
        if not self.frontmatter:
            return None
        value = self.frontmatter.get("description")
        if isinstance(value, str) and value.strip():
            return " ".join(value.split())
        return None

    @property
    def line_count(self) -> int:
        """Return total number of lines in the raw document."""
        if not self.raw_text:
            return 0
        return len(self.raw_text.splitlines())

    @property
    def estimated_tokens(self) -> int:
        """Rough deterministic token estimate (~4 characters per token)."""
        if not self.raw_text:
            return 0
        return max(1, len(self.raw_text) // 4)


@dataclass(frozen=True)
class Issue:
    """A single lint diagnostic produced by a rule."""

    rule: str
    severity: Severity
    path: str
    line: int
    message: str


@dataclass(frozen=True)
class LintReport:
    """Aggregated lint result for a scanned directory or file."""

    root: str
    documents: list[Document]
    issues: list[Issue]

    @property
    def error_count(self) -> int:
        """Number of error-severity issues."""
        return sum(1 for item in self.issues if item.severity == "error")

    @property
    def warning_count(self) -> int:
        """Number of warning-severity issues."""
        return sum(1 for item in self.issues if item.severity == "warning")

    @property
    def skill_count(self) -> int:
        """Number of SKILL.md documents scanned."""
        return sum(1 for doc in self.documents if doc.kind == "skill")

    @property
    def agent_guide_count(self) -> int:
        """Number of AGENTS.md / CLAUDE.md documents scanned."""
        return sum(1 for doc in self.documents if doc.kind == "agent_guide")
