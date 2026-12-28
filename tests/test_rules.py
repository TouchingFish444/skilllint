"""Offline unit tests for deterministic lint rules."""

from __future__ import annotations

from pathlib import Path

from skilllint.rules import lint_path


def test_lint_passes_on_clean_repository(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text(
        "# Agents\nSee [Guide](docs/guide.md) and [Web](https://example.com).\n",
        encoding="utf-8",
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")

    skill_dir = tmp_path / "skills" / "binary-triage"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\nname: binary-triage\ndescription: Triage binaries.\n---\n\n"
        "Use [Template](templates/out.md) and anchor [Top](#top).\n",
        encoding="utf-8",
    )
    (skill_dir / "templates").mkdir()
    (skill_dir / "templates" / "out.md").write_text("# Out\n", encoding="utf-8")

    report = lint_path(tmp_path)
    assert report.error_count == 0
    assert report.warning_count == 0
    assert report.skill_count == 1
    assert report.agent_guide_count == 1


def test_lint_detects_frontmatter_and_skill_metadata_issues(tmp_path: Path) -> None:
    # SK001: missing frontmatter
    d1 = tmp_path / "skills" / "no-fm"
    d1.mkdir(parents=True)
    (d1 / "SKILL.md").write_text("# No frontmatter\n", encoding="utf-8")

    # SK001: invalid YAML
    d2 = tmp_path / "skills" / "bad-yaml"
    d2.mkdir(parents=True)
    (d2 / "SKILL.md").write_text("---\nname: [broken\n---\nHi\n", encoding="utf-8")

    # SK002, SK003, SK007: empty mapping and empty body
    d3 = tmp_path / "skills" / "empty-fields"
    d3.mkdir(parents=True)
    (d3 / "SKILL.md").write_text("---\n---\n   \n", encoding="utf-8")

    # SK004 + SK005: bad naming style and folder mismatch
    d4 = tmp_path / "skills" / "wrong-folder"
    d4.mkdir(parents=True)
    (d4 / "SKILL.md").write_text(
        "---\nname: Bad_Name\ndescription: Desc\n---\nBody\n",
        encoding="utf-8",
    )

    report = lint_path(tmp_path)
    rules = {issue.rule for issue in report.issues}
    assert {"SK001", "SK002", "SK003", "SK004", "SK005", "SK007"}.issubset(rules)


def test_lint_detects_duplicate_skill_names(tmp_path: Path) -> None:
    for folder in ("a/dup-skill", "b/dup-skill"):
        d = tmp_path / folder
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(
            "---\nname: dup-skill\ndescription: Duplicate test\n---\nBody\n",
            encoding="utf-8",
        )

    report = lint_path(tmp_path)
    sk006 = [issue for issue in report.issues if issue.rule == "SK006"]
    assert len(sk006) == 1
    assert sk006[0].severity == "error"


def test_lint_detects_broken_links_local_paths_secrets_and_oversized_files(
    tmp_path: Path,
) -> None:
    fake_token = "ghp_" + "A" * 24
    content = (
        "# Agents\n"
        "Broken link: [Missing](docs/nope.md#sec)\n"
        "Local path: C:\\Users\\alice\\secret-project\n"
        f"Leaked token: {fake_token}\n"
        "```bash\n"
        "# Paths inside fenced code blocks are ignored for SEC001\n"
        "cd /Users/example/demo\n"
        "```\n" + "\n".join(f"line {i}" for i in range(20))
    )
    (tmp_path / "AGENTS.md").write_text(content, encoding="utf-8")

    report = lint_path(tmp_path, max_lines=10)
    by_rule = {issue.rule: issue for issue in report.issues}

    assert "LN001" in by_rule
    assert "SEC001" in by_rule
    assert "C:\\Users\\alice\\secret-project" in by_rule["SEC001"].message
    assert "SEC002" in by_rule and by_rule["SEC002"].severity == "error"
    assert "CTX001" in by_rule
    # Ensure fenced code path did not trigger a second SEC001
    assert sum(1 for i in report.issues if i.rule == "SEC001") == 1


def test_lint_supports_ignore_rules_and_extra_ignore_dirs(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text(
        "\n".join(f"line {i}" for i in range(15)), encoding="utf-8"
    )
    vendored = tmp_path / "local" / "external-skill"
    vendored.mkdir(parents=True)
    (vendored / "SKILL.md").write_text("# Broken external skill\n", encoding="utf-8")

    report = lint_path(
        tmp_path,
        max_lines=10,
        ignore_rules=["ctx001"],
        extra_ignore_dirs=["local"],
    )
    assert len(report.documents) == 1
    assert report.error_count == 0
    assert report.warning_count == 0
