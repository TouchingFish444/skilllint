"""Command-line interface for skilllint."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from skilllint.graph import build_skill_graph, format_graph_mermaid, format_graph_text
from skilllint.index import format_index_json, format_index_markdown
from skilllint.models import LintReport
from skilllint.parser import load_documents
from skilllint.rules import DEFAULT_MAX_LINES, lint_path
from skilllint.scaffold import init_agents, init_skill


def format_lint_text(report: LintReport) -> str:
    """Render a LintReport as human-readable terminal text."""
    lines: list[str] = []
    for issue in report.issues:
        tag = issue.severity.upper()
        lines.append(
            f"[{tag}] {issue.path}:{issue.line} ({issue.rule}) {issue.message}"
        )

    summary = (
        f"Checked {len(report.documents)} file(s) "
        f"({report.skill_count} skill(s), {report.agent_guide_count} agent guide(s)): "
        f"{report.error_count} error(s), {report.warning_count} warning(s)."
    )
    if lines:
        lines.append("")
    lines.append(summary)
    return "\n".join(lines)


def format_lint_json(report: LintReport) -> str:
    """Serialize a LintReport as formatted JSON."""
    payload = {
        "root": report.root,
        "summary": {
            "files": len(report.documents),
            "skills": report.skill_count,
            "agent_guides": report.agent_guide_count,
            "errors": report.error_count,
            "warnings": report.warning_count,
        },
        "issues": [
            {
                "rule": item.rule,
                "severity": item.severity,
                "path": item.path,
                "line": item.line,
                "message": item.message,
            }
            for item in report.issues
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def _write_or_print(content: str, output: str | None) -> None:
    if output:
        out_path = Path(output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content + "\n", encoding="utf-8")
        print(f"Wrote output to {out_path}")
    else:
        print(content)


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="skilllint",
        description=(
            "Deterministic linter, indexer, and dependency graph generator for "
            "AI Coding Agent SKILL.md and AGENTS.md files."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    lint_cmd = subparsers.add_parser(
        "lint", help="Validate SKILL.md, AGENTS.md, and CLAUDE.md files."
    )
    lint_cmd.add_argument("path", help="Directory or file to scan.")
    lint_cmd.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format (default: text).",
    )
    lint_cmd.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as failures (return exit code 1).",
    )
    lint_cmd.add_argument(
        "--max-lines",
        type=int,
        default=DEFAULT_MAX_LINES,
        help=f"Maximum recommended line count per file (default: {DEFAULT_MAX_LINES}).",
    )
    lint_cmd.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="DIR",
        help="Directory name to exclude from scanning (repeatable).",
    )
    lint_cmd.add_argument(
        "--ignore-rule",
        action="append",
        default=[],
        metavar="RULE",
        help="Lint rule ID to suppress, e.g. CTX001 (repeatable).",
    )

    index_cmd = subparsers.add_parser(
        "index", help="Generate a Markdown or JSON inventory of agent files."
    )
    index_cmd.add_argument("path", help="Directory or file to scan.")
    index_cmd.add_argument(
        "--format",
        choices=("md", "json"),
        default="md",
        help="Output format (default: md).",
    )
    index_cmd.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="DIR",
        help="Directory name to exclude from scanning (repeatable).",
    )
    index_cmd.add_argument("-o", "--output", help="Write output to a file path.")

    graph_cmd = subparsers.add_parser(
        "graph", help="Analyze cross-skill references and render a dependency graph."
    )
    graph_cmd.add_argument("path", help="Directory or file to scan.")
    graph_cmd.add_argument(
        "--format",
        choices=("mermaid", "text"),
        default="mermaid",
        help="Output format (default: mermaid).",
    )
    graph_cmd.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="DIR",
        help="Directory name to exclude from scanning (repeatable).",
    )
    graph_cmd.add_argument("-o", "--output", help="Write output to a file path.")

    init_cmd = subparsers.add_parser(
        "init", help="Scaffold a compliant SKILL.md or AGENTS.md template."
    )
    init_cmd.add_argument(
        "kind", choices=("skill", "agents"), help="Template type to generate."
    )
    init_cmd.add_argument("path", help="Target directory (or .md path for agents).")
    init_cmd.add_argument(
        "--name", help="Skill name (required for 'skill') or project name."
    )
    init_cmd.add_argument("--description", help="Optional skill description.")
    init_cmd.add_argument(
        "--force", action="store_true", help="Overwrite existing target file."
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point returning process exit code."""
    args = build_parser().parse_args(argv)
    try:
        if args.command == "lint":
            report = lint_path(
                Path(args.path),
                max_lines=args.max_lines,
                ignore_rules=args.ignore_rule,
                extra_ignore_dirs=args.exclude,
            )
            rendered = (
                format_lint_json(report)
                if args.format == "json"
                else format_lint_text(report)
            )
            print(rendered)
            if report.error_count > 0 or (args.strict and report.warning_count > 0):
                return 1
            return 0

        if args.command == "index":
            docs = load_documents(Path(args.path), extra_ignore_dirs=args.exclude)
            rendered = (
                format_index_json(docs, root=args.path)
                if args.format == "json"
                else format_index_markdown(docs)
            )
            _write_or_print(rendered, args.output)
            return 0

        if args.command == "graph":
            docs = load_documents(Path(args.path), extra_ignore_dirs=args.exclude)
            graph = build_skill_graph(docs)
            rendered = (
                format_graph_text(graph)
                if args.format == "text"
                else format_graph_mermaid(graph)
            )
            _write_or_print(rendered, args.output)
            return 0

        if args.command == "init":
            if args.kind == "skill":
                if not args.name:
                    raise ValueError("--name is required when initializing a skill")
                created = init_skill(
                    Path(args.path),
                    name=args.name,
                    description=args.description,
                    force=args.force,
                )
            else:
                created = init_agents(
                    Path(args.path),
                    project_name=args.name,
                    force=args.force,
                )
            print(f"Created {created}")
            return 0
    except (FileNotFoundError, FileExistsError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0
