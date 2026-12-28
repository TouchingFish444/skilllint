"""Deterministic lint rules for SKILL.md, AGENTS.md, and CLAUDE.md files."""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path
from urllib.parse import unquote

from skilllint.models import Document, Issue, LintReport
from skilllint.parser import iter_non_code_lines, load_documents

DEFAULT_MAX_LINES: int = 500
_SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_EXTERNAL_SCHEMES = ("http://", "https://", "mailto:", "tel:", "skill://", "data:")

_LOCAL_PATH_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"[A-Za-z]:\\Users\\[^\s\"'`<>|]+"),
    re.compile(r"(?<![\w.-])/Users/[A-Za-z0-9._-]+(?:/[^\s\"'`<>|]*)?"),
    re.compile(r"(?<![\w.-])/home/[A-Za-z0-9._-]+(?:/[^\s\"'`<>|]*)?"),
)

_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("OpenAI-style API key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("AWS access key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)


def _check_skill_metadata(doc: Document) -> list[Issue]:
    """Validate YAML frontmatter and metadata fields of a SKILL.md document."""
    issues: list[Issue] = []

    if doc.frontmatter_error is not None:
        issues.append(
            Issue(
                rule="SK001",
                severity="error",
                path=doc.rel_path,
                line=1,
                message=doc.frontmatter_error,
            )
        )
        return issues

    if not doc.has_frontmatter or doc.frontmatter is None:
        issues.append(
            Issue(
                rule="SK001",
                severity="error",
                path=doc.rel_path,
                line=1,
                message="SKILL.md is missing a YAML frontmatter block ('---')",
            )
        )
        return issues

    name = doc.skill_name
    if not name:
        issues.append(
            Issue(
                rule="SK002",
                severity="error",
                path=doc.rel_path,
                line=1,
                message="Missing or empty required frontmatter field 'name'",
            )
        )
    else:
        if len(name) > 64 or not _SKILL_NAME_RE.match(name):
            issues.append(
                Issue(
                    rule="SK004",
                    severity="warning",
                    path=doc.rel_path,
                    line=1,
                    message=(
                        f"Skill name '{name}' should be lowercase kebab-case "
                        "(a-z, 0-9, hyphens) and <= 64 characters"
                    ),
                )
            )
        parent_name = doc.path.parent.name
        if parent_name and parent_name != name:
            issues.append(
                Issue(
                    rule="SK005",
                    severity="warning",
                    path=doc.rel_path,
                    line=1,
                    message=(
                        f"Skill name '{name}' does not match parent directory "
                        f"'{parent_name}'"
                    ),
                )
            )

    if not doc.description:
        issues.append(
            Issue(
                rule="SK003",
                severity="error",
                path=doc.rel_path,
                line=1,
                message="Missing or empty required frontmatter field 'description'",
            )
        )

    if not doc.body.strip():
        issues.append(
            Issue(
                rule="SK007",
                severity="warning",
                path=doc.rel_path,
                line=doc.body_start_line,
                message="SKILL.md has an empty instruction body",
            )
        )

    return issues


def _check_relative_links(doc: Document) -> list[Issue]:
    """Verify that relative file links in Markdown exist on disk."""
    issues: list[Issue] = []
    for link in doc.links:
        target = link.target
        lower = target.lower()
        if target.startswith("#") or lower.startswith(_EXTERNAL_SCHEMES):
            continue
        if target.startswith("<") or "{" in target:
            continue

        path_part = target.split("#", 1)[0].split("?", 1)[0]
        if not path_part:
            continue

        decoded = unquote(path_part)
        if decoded.startswith("/") or re.match(r"^[A-Za-z]:[\\/]", decoded):
            continue

        candidate = (doc.path.parent / decoded).resolve()
        if not candidate.exists():
            issues.append(
                Issue(
                    rule="LN001",
                    severity="warning",
                    path=doc.rel_path,
                    line=link.line,
                    message=f"Broken relative link: '{target}'",
                )
            )

    return issues


def _check_security_and_hygiene(doc: Document) -> list[Issue]:
    """Scan for hardcoded local user paths and potential secret leaks."""
    issues: list[Issue] = []
    for line_no, line in iter_non_code_lines(doc.body, start_line=doc.body_start_line):
        for pattern in _LOCAL_PATH_PATTERNS:
            match = pattern.search(line)
            if match:
                issues.append(
                    Issue(
                        rule="SEC001",
                        severity="warning",
                        path=doc.rel_path,
                        line=line_no,
                        message=f"Hardcoded local user path detected: '{match.group(0)}'",
                    )
                )
                break

    for line_no, line in enumerate(doc.raw_text.splitlines(), start=1):
        for label, pattern in _SECRET_PATTERNS:
            if pattern.search(line):
                issues.append(
                    Issue(
                        rule="SEC002",
                        severity="error",
                        path=doc.rel_path,
                        line=line_no,
                        message=f"Potential secret detected ({label})",
                    )
                )
                break

    return issues


def _check_context_size(doc: Document, max_lines: int) -> list[Issue]:
    """Warn when an agent context document exceeds *max_lines*."""
    if max_lines > 0 and doc.line_count > max_lines:
        return [
            Issue(
                rule="CTX001",
                severity="warning",
                path=doc.rel_path,
                line=1,
                message=(
                    f"Document has {doc.line_count} lines (~{doc.estimated_tokens} tokens), "
                    f"exceeding limit of {max_lines} lines"
                ),
            )
        ]
    return []


def lint_documents(
    documents: list[Document],
    root: str,
    max_lines: int = DEFAULT_MAX_LINES,
    ignore_rules: Iterable[str] | None = None,
) -> LintReport:
    """Run all deterministic lint rules over *documents*."""
    ignored = {rule.strip().upper() for rule in ignore_rules} if ignore_rules else set()
    issues: list[Issue] = []
    seen_skills: dict[str, str] = {}

    for doc in documents:
        if doc.kind == "skill":
            issues.extend(_check_skill_metadata(doc))
            if doc.skill_name:
                if doc.skill_name in seen_skills:
                    first_path = seen_skills[doc.skill_name]
                    issues.append(
                        Issue(
                            rule="SK006",
                            severity="error",
                            path=doc.rel_path,
                            line=1,
                            message=(
                                f"Duplicate skill name '{doc.skill_name}' "
                                f"(already defined in '{first_path}')"
                            ),
                        )
                    )
                else:
                    seen_skills[doc.skill_name] = doc.rel_path

        issues.extend(_check_relative_links(doc))
        issues.extend(_check_security_and_hygiene(doc))
        issues.extend(_check_context_size(doc, max_lines=max_lines))

    if ignored:
        issues = [item for item in issues if item.rule.upper() not in ignored]

    issues.sort(key=lambda item: (item.path, item.line, item.rule))
    return LintReport(root=root, documents=documents, issues=issues)


def lint_path(
    root: Path,
    max_lines: int = DEFAULT_MAX_LINES,
    ignore_rules: Iterable[str] | None = None,
    extra_ignore_dirs: Iterable[str] | None = None,
) -> LintReport:
    """Discover, parse, and lint all agent context documents under *root*."""
    documents = load_documents(root, extra_ignore_dirs=extra_ignore_dirs)
    return lint_documents(
        documents,
        root=str(root),
        max_lines=max_lines,
        ignore_rules=ignore_rules,
    )
