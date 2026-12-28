"""Index generation (Markdown and JSON) for discovered agent guides and skills."""

from __future__ import annotations

import json
from typing import Any

from skilllint.models import Document

_MAX_DESC_PREVIEW = 120


def _escape_md_cell(text: str) -> str:
    """Escape pipe characters and normalize whitespace for Markdown table cells."""
    return " ".join(text.split()).replace("|", r"\|")


def _truncate(text: str, limit: int = _MAX_DESC_PREVIEW) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def build_index_data(documents: list[Document], root: str) -> dict[str, Any]:
    """Build a JSON-serializable inventory dictionary for *documents*."""
    skills = [
        {
            "name": doc.skill_name or "(unnamed)",
            "path": doc.rel_path,
            "description": doc.description or "",
            "lines": doc.line_count,
            "estimated_tokens": doc.estimated_tokens,
            "resource_count": len(doc.resource_files),
            "resources": doc.resource_files,
        }
        for doc in documents
        if doc.kind == "skill"
    ]
    guides = [
        {
            "path": doc.rel_path,
            "lines": doc.line_count,
            "estimated_tokens": doc.estimated_tokens,
        }
        for doc in documents
        if doc.kind == "agent_guide"
    ]
    return {
        "root": root,
        "summary": {
            "total_files": len(documents),
            "skill_count": len(skills),
            "agent_guide_count": len(guides),
        },
        "agent_guides": guides,
        "skills": skills,
    }


def format_index_markdown(documents: list[Document]) -> str:
    """Format discovered agent guides and skills as Markdown tables."""
    guides = [doc for doc in documents if doc.kind == "agent_guide"]
    skills = [doc for doc in documents if doc.kind == "skill"]

    sections: list[str] = ["# Agent Context Index"]

    if guides:
        lines = [
            "## Agent Guides",
            "",
            "| File | Lines | Est. Tokens |",
            "| --- | ---: | ---: |",
        ]
        for doc in guides:
            lines.append(
                f"| `{doc.rel_path}` | {doc.line_count} | {doc.estimated_tokens} |"
            )
        sections.append("\n".join(lines))

    if skills:
        lines = [
            "## Skills",
            "",
            "| Skill | Path | Resources | Description |",
            "| --- | --- | ---: | --- |",
        ]
        for doc in skills:
            name = doc.skill_name or "(unnamed)"
            desc = _escape_md_cell(_truncate(doc.description or "—"))
            lines.append(
                f"| `{name}` | `{doc.rel_path}` | {len(doc.resource_files)} | {desc} |"
            )
        sections.append("\n".join(lines))

    if not guides and not skills:
        sections.append("_No SKILL.md, AGENTS.md, or CLAUDE.md files found._")

    return "\n\n".join(sections)


def format_index_json(documents: list[Document], root: str) -> str:
    """Serialize discovered agent guides and skills as formatted JSON."""
    return json.dumps(build_index_data(documents, root), indent=2, ensure_ascii=False)
