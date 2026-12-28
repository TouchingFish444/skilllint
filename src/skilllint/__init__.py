"""Public API exports for skilllint."""

from skilllint.cli import main
from skilllint.discovery import discover_files
from skilllint.graph import (
    SkillGraph,
    build_skill_graph,
    format_graph_mermaid,
    format_graph_text,
)
from skilllint.index import (
    build_index_data,
    format_index_json,
    format_index_markdown,
)
from skilllint.models import Document, Issue, LinkRef, LintReport
from skilllint.parser import load_documents, parse_document, split_frontmatter
from skilllint.rules import DEFAULT_MAX_LINES, lint_documents, lint_path
from skilllint.scaffold import init_agents, init_skill

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_MAX_LINES",
    "Document",
    "Issue",
    "LinkRef",
    "LintReport",
    "SkillGraph",
    "__version__",
    "build_index_data",
    "build_skill_graph",
    "discover_files",
    "format_graph_mermaid",
    "format_graph_text",
    "format_index_json",
    "format_index_markdown",
    "init_agents",
    "init_skill",
    "lint_documents",
    "lint_path",
    "load_documents",
    "main",
    "parse_document",
    "split_frontmatter",
]
