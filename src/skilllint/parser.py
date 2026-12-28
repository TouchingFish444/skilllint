"""YAML frontmatter and Markdown link parser for agent context files."""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml

from skilllint.discovery import (
    DEFAULT_IGNORE_DIRS,
    collect_skill_resources,
    discover_files,
)
from skilllint.models import DocKind, Document, LinkRef

_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
_INLINE_CODE_RE = re.compile(r"`[^`]*`")
_MD_LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")


def split_frontmatter(
    text: str,
) -> tuple[bool, dict[str, Any] | None, str | None, str, int]:
    """Split optional YAML frontmatter from Markdown body.

    Returns ``(has_frontmatter, data, error, body, body_start_line)``.
    """
    normalized = text.lstrip("\ufeff")
    lines = normalized.splitlines()
    if not lines or lines[0].strip() != "---":
        return False, None, None, normalized, 1

    closing_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            closing_idx = idx
            break

    if closing_idx is None:
        return (
            True,
            None,
            "Unterminated YAML frontmatter block (missing closing '---')",
            "",
            len(lines) + 1,
        )

    yaml_text = "\n".join(lines[1:closing_idx])
    body_lines = lines[closing_idx + 1 :]
    body = "\n".join(body_lines)
    body_start_line = closing_idx + 2

    try:
        parsed = yaml.safe_load(yaml_text)
    except yaml.YAMLError as exc:
        return True, None, f"Invalid YAML frontmatter: {exc}", body, body_start_line

    if parsed is None:
        return True, {}, None, body, body_start_line

    if not isinstance(parsed, dict):
        return (
            True,
            None,
            "YAML frontmatter must be a key-value mapping",
            body,
            body_start_line,
        )

    return True, parsed, None, body, body_start_line


def _clean_link_target(raw_target: str) -> str:
    """Normalize a raw Markdown link destination by removing angle brackets and titles."""
    target = raw_target.strip()
    if not target:
        return ""
    if target.startswith("<") and ">" in target:
        return target[1 : target.index(">")].strip()
    return target.split()[0]


def iter_non_code_lines(text: str, start_line: int = 1) -> list[tuple[int, str]]:
    """Return ``(line_number, line_text)`` pairs outside fenced code blocks."""
    result: list[tuple[int, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0

    for offset, line in enumerate(text.splitlines()):
        line_no = start_line + offset
        match = _FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                continue
            if marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
                fence_char = ""
                fence_len = 0
                continue

        if not in_fence:
            result.append((line_no, line))

    return result


def extract_markdown_links(body: str, start_line: int = 1) -> list[LinkRef]:
    """Extract Markdown links ``[label](target)`` outside fenced and inline code."""
    links: list[LinkRef] = []
    for line_no, line in iter_non_code_lines(body, start_line=start_line):
        scrubbed = _INLINE_CODE_RE.sub("", line)
        for match in _MD_LINK_RE.finditer(scrubbed):
            target = _clean_link_target(match.group(1))
            if target:
                links.append(LinkRef(target=target, line=line_no))
    return links


def parse_document(path: Path, root: Path, kind: DocKind) -> Document:
    """Read and parse a single agent context document from disk."""
    resolved_path = path.resolve()
    resolved_root = root.resolve()
    if resolved_root.is_file():
        rel_path = resolved_path.name
    else:
        rel_path = resolved_path.relative_to(resolved_root).as_posix()

    raw_text = resolved_path.read_text(encoding="utf-8")
    has_fm, frontmatter, fm_error, body, body_start_line = split_frontmatter(raw_text)
    links = extract_markdown_links(body, start_line=body_start_line)
    resources = collect_skill_resources(resolved_path) if kind == "skill" else []

    return Document(
        path=resolved_path,
        rel_path=rel_path,
        kind=kind,
        raw_text=raw_text,
        body=body,
        body_start_line=body_start_line,
        has_frontmatter=has_fm,
        frontmatter=frontmatter,
        frontmatter_error=fm_error,
        links=links,
        resource_files=resources,
    )


def load_documents(
    root: Path,
    extra_ignore_dirs: Iterable[str] | None = None,
) -> list[Document]:
    """Discover and parse all agent context documents under *root*."""
    ignore_dirs = (
        DEFAULT_IGNORE_DIRS | frozenset(extra_ignore_dirs)
        if extra_ignore_dirs
        else DEFAULT_IGNORE_DIRS
    )
    discovered = discover_files(root, ignore_dirs=ignore_dirs)
    return [parse_document(path, root, kind) for path, kind in discovered]
