"""Cross-skill reference graph extraction and rendering."""

from __future__ import annotations

import re
from dataclasses import dataclass

from skilllint.models import Document
from skilllint.parser import iter_non_code_lines


@dataclass(frozen=True)
class SkillGraph:
    """Directed graph of cross-references between skills in a repository."""

    nodes: list[str]
    edges: list[tuple[str, str]]
    isolated: list[str]


def _extract_referenced_skills(doc: Document, known_names: set[str]) -> set[str]:
    """Find references to other known skills in non-code text and description.

    Hyphenated kebab-case skill names (e.g. ``psg3-evidence-review``) are matched
    both with backticks/``skill://`` and as bare identifier tokens. Single-word
    skill names (e.g. ``commit``) require backticks or ``skill://`` to prevent
    false positives in natural-language prose.
    """
    source = doc.skill_name
    candidates = known_names - ({source} if source else set())
    if not candidates:
        return set()

    searchable_chunks = [line for _, line in iter_non_code_lines(doc.body)]
    if doc.description:
        searchable_chunks.append(doc.description)
    searchable_text = "\n".join(searchable_chunks)

    found: set[str] = set()
    for target in candidates:
        escaped = re.escape(target)
        if "-" in target:
            pattern = re.compile(
                rf"(?:`{escaped}`|skill://{escaped}(?:/|\b)|"
                rf"(?<![A-Za-z0-9_-]){escaped}(?![A-Za-z0-9_-]))"
            )
        else:
            pattern = re.compile(rf"(?:`{escaped}`|skill://{escaped}(?:/|\b))")
        if pattern.search(searchable_text):
            found.add(target)
    return found


def build_skill_graph(documents: list[Document]) -> SkillGraph:
    """Build a directed reference graph across all named skills in *documents*."""
    skill_docs = [doc for doc in documents if doc.kind == "skill" and doc.skill_name]
    known_names = {doc.skill_name for doc in skill_docs if doc.skill_name}
    nodes = sorted(known_names)

    edge_set: set[tuple[str, str]] = set()
    connected: set[str] = set()

    for doc in skill_docs:
        assert doc.skill_name is not None
        for target in _extract_referenced_skills(doc, known_names):
            edge_set.add((doc.skill_name, target))
            connected.add(doc.skill_name)
            connected.add(target)

    edges = sorted(edge_set)
    isolated = [node for node in nodes if node not in connected]
    return SkillGraph(nodes=nodes, edges=edges, isolated=isolated)


def _mermaid_id(name: str) -> str:
    return "skill_" + re.sub(r"[^a-zA-Z0-9_]", "_", name)


def format_graph_mermaid(graph: SkillGraph) -> str:
    """Render *graph* as a Mermaid ``flowchart LR`` diagram."""
    lines = ["flowchart LR"]
    if not graph.nodes:
        lines.append('    empty["No named skills found"]')
        return "\n".join(lines)

    for node in graph.nodes:
        lines.append(f'    {_mermaid_id(node)}["{node}"]')

    for src, dst in graph.edges:
        lines.append(f"    {_mermaid_id(src)} --> {_mermaid_id(dst)}")

    return "\n".join(lines)


def format_graph_text(graph: SkillGraph) -> str:
    """Render *graph* as a plain-text adjacency summary."""
    if not graph.nodes:
        return "No named skills found."

    lines = [
        f"Skills: {len(graph.nodes)}, References: {len(graph.edges)}",
    ]
    if graph.edges:
        lines.append("")
        lines.append("Edges:")
        for src, dst in graph.edges:
            lines.append(f"  {src} -> {dst}")

    if graph.isolated:
        lines.append("")
        lines.append("Isolated skills: " + ", ".join(graph.isolated))

    return "\n".join(lines)
