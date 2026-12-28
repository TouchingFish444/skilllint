"""Offline unit tests for file discovery and Markdown/YAML parsing."""

from __future__ import annotations

from pathlib import Path

import pytest

from skilllint.discovery import collect_skill_resources, discover_files
from skilllint.parser import (
    extract_markdown_links,
    load_documents,
    split_frontmatter,
)


def test_split_frontmatter_parses_valid_yaml_and_bom() -> None:
    text = "\ufeff---\nname: demo-skill\ndescription: Demo description\n---\n# Title\nBody\n"
    has_fm, data, error, body, start_line = split_frontmatter(text)

    assert has_fm is True
    assert error is None
    assert data == {"name": "demo-skill", "description": "Demo description"}
    assert body == "# Title\nBody"
    assert start_line == 5


def test_split_frontmatter_handles_missing_unterminated_and_invalid_yaml() -> None:
    has_fm, data, error, body, start_line = split_frontmatter("# Plain doc\n")
    assert (has_fm, data, error, start_line) == (False, None, None, 1)
    assert body == "# Plain doc\n"

    has_fm, data, error, _, _ = split_frontmatter("---\nname: broken\n")
    assert has_fm is True and data is None and error is not None
    assert "Unterminated" in error

    has_fm, data, error, _, _ = split_frontmatter("---\nname: [unclosed\n---\nBody\n")
    assert has_fm is True and data is None and error is not None
    assert "Invalid YAML" in error

    has_fm, data, error, _, _ = split_frontmatter("---\n- just-a-list\n---\nBody\n")
    assert has_fm is True and data is None and error is not None
    assert "mapping" in error

    has_fm, data, error, _, _ = split_frontmatter("---\n---\nBody\n")
    assert has_fm is True and data == {} and error is None


def test_extract_markdown_links_skips_fenced_and_inline_code() -> None:
    body = (
        "Read [Guide](docs/guide.md) and `[Inline](ignored.md)`.\n"
        "```markdown\n"
        "[Inside Fence](ignored2.md)\n"
        "```\n"
        'See [Ref](<references/my file.md> "title") and ![Img](logo.png).\n'
    )
    links = extract_markdown_links(body, start_line=10)

    assert [(link.target, link.line) for link in links] == [
        ("docs/guide.md", 10),
        ("references/my file.md", 14),
    ]


def test_discover_files_walks_repo_skips_ignored_and_supports_single_file(
    tmp_path: Path,
) -> None:
    (tmp_path / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
    skill_dir = tmp_path / ".claude" / "skills" / "demo"
    skill_dir.mkdir(parents=True)
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(
        "---\nname: demo\ndescription: Demo\n---\nHi\n", encoding="utf-8"
    )
    (skill_dir / "references").mkdir()
    (skill_dir / "references" / "ref.md").write_text("ref\n", encoding="utf-8")

    # Ignored directory should not be scanned
    ignored = tmp_path / ".venv" / "SKILL.md"
    ignored.parent.mkdir()
    ignored.write_text("---\nname: ignored\ndescription: x\n---\n", encoding="utf-8")

    found = discover_files(tmp_path)
    assert [(p.relative_to(tmp_path).as_posix(), kind) for p, kind in found] == [
        (".claude/skills/demo/SKILL.md", "skill"),
        ("AGENTS.md", "agent_guide"),
    ]
    assert collect_skill_resources(skill_file) == ["references/ref.md"]

    single = discover_files(skill_file)
    assert single == [(skill_file.resolve(), "skill")]

    docs = load_documents(tmp_path)
    assert len(docs) == 2
    assert docs[0].resource_files == ["references/ref.md"]


def test_discover_files_errors_on_missing_or_unsupported_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        discover_files(tmp_path / "does-not-exist")

    other = tmp_path / "README.md"
    other.write_text("# Readme\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported file"):
        discover_files(other)
