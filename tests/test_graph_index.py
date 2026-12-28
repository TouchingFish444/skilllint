"""Offline unit tests for skill graph, index generation, and scaffolding."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from skilllint.graph import build_skill_graph, format_graph_mermaid, format_graph_text
from skilllint.index import build_index_data, format_index_json, format_index_markdown
from skilllint.parser import load_documents
from skilllint.rules import lint_path
from skilllint.scaffold import init_agents, init_skill


def test_graph_extracts_cross_skill_references_and_isolated_nodes(
    tmp_path: Path,
) -> None:
    skills = {
        "entry": (
            "---\nname: entry\ndescription: Start here then use `triage`.\n---\n"
            "Hand off to `triage` or `skill://deep/patterns.md`.\n"
        ),
        "triage": (
            "---\nname: triage\ndescription: Survey target.\n---\nThen read `deep`.\n"
        ),
        "deep": "---\nname: deep\ndescription: Deep dive.\n---\nDone.\n",
        "solo": "---\nname: solo\ndescription: Standalone helper.\n---\nAlone.\n",
    }
    for name, text in skills.items():
        d = tmp_path / "skills" / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(text, encoding="utf-8")

    docs = load_documents(tmp_path)
    graph = build_skill_graph(docs)

    assert graph.nodes == ["deep", "entry", "solo", "triage"]
    assert graph.edges == [
        ("entry", "deep"),
        ("entry", "triage"),
        ("triage", "deep"),
    ]
    assert graph.isolated == ["solo"]

    mermaid = format_graph_mermaid(graph)
    assert "flowchart LR" in mermaid
    assert "skill_entry --> skill_triage" in mermaid

    text = format_graph_text(graph)
    assert "Skills: 4, References: 3" in text
    assert "Isolated skills: solo" in text


def test_index_generates_markdown_and_json(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("# Agents\nRules.\n", encoding="utf-8")
    d = tmp_path / "skills" / "demo"
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(
        "---\nname: demo\ndescription: Demo | with pipe\n---\nInstructions.\n",
        encoding="utf-8",
    )
    (d / "notes.md").write_text("extra\n", encoding="utf-8")

    docs = load_documents(tmp_path)
    md = format_index_markdown(docs)
    assert "## Agent Guides" in md
    assert "## Skills" in md
    assert r"Demo \| with pipe" in md

    data = build_index_data(docs, root=str(tmp_path))
    assert data["summary"] == {
        "total_files": 2,
        "skill_count": 1,
        "agent_guide_count": 1,
    }
    parsed_json = json.loads(format_index_json(docs, root=str(tmp_path)))
    assert parsed_json["skills"][0]["resource_count"] == 1


def test_scaffold_creates_lint_clean_skill_and_agents_files(tmp_path: Path) -> None:
    skill_file = init_skill(tmp_path / "skills", name="my-helper")
    agents_file = init_agents(tmp_path, project_name="demo-app")

    assert skill_file.exists()
    assert agents_file.exists()

    report = lint_path(tmp_path)
    assert report.error_count == 0
    assert report.warning_count == 0

    with pytest.raises(FileExistsError):
        init_skill(tmp_path / "skills", name="my-helper")

    with pytest.raises(ValueError, match="Invalid skill name"):
        init_skill(tmp_path / "skills", name="Bad Name!")

    # Overwrite works when force=True
    overwritten = init_agents(tmp_path / "AGENTS.md", project_name="v2", force=True)
    assert "v2" in overwritten.read_text(encoding="utf-8")


def test_graph_matches_bare_hyphenated_names_but_not_plain_single_words(
    tmp_path: Path,
) -> None:
    skills = {
        "code-review": (
            "---\nname: code-review\n"
            "description: 仅复核历史证据时用 evidence-review，然后 commit 改动。\n"
            "---\n"
            "Please commit carefully after checking evidence-review.\n"
        ),
        "evidence-review": (
            "---\nname: evidence-review\ndescription: Verify evidence.\n---\nDone.\n"
        ),
        "commit": ("---\nname: commit\ndescription: Format git commits.\n---\nDone.\n"),
    }
    for name, text in skills.items():
        d = tmp_path / "skills" / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(text, encoding="utf-8")

    graph = build_skill_graph(load_documents(tmp_path))
    assert graph.edges == [("code-review", "evidence-review")]
    assert graph.isolated == ["commit"]


def test_empty_repo_index_and_graph_rendering(tmp_path: Path) -> None:
    docs = load_documents(tmp_path)
    assert "No SKILL.md" in format_index_markdown(docs)
    graph = build_skill_graph(docs)
    assert "No named skills found" in format_graph_mermaid(graph)
    assert "No named skills found." in format_graph_text(graph)
