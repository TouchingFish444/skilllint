"""Offline unit tests for the skilllint CLI entry point."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from skilllint.cli import main


def test_cli_init_then_lint_index_and_graph_workflow(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["init", "agents", str(tmp_path), "--name", "sample"]) == 0
    assert main(["init", "skill", str(tmp_path / "skills"), "--name", "triage"]) == 0
    capsys.readouterr()

    # Lint passes in both text and json modes
    assert main(["lint", str(tmp_path), "--strict"]) == 0
    out = capsys.readouterr().out
    assert "0 error(s), 0 warning(s)" in out

    assert main(["lint", str(tmp_path), "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["errors"] == 0
    assert payload["summary"]["skills"] == 1

    # Index to file
    index_out = tmp_path / "out" / "INDEX.md"
    assert main(["index", str(tmp_path), "-o", str(index_out)]) == 0
    assert "`triage`" in index_out.read_text(encoding="utf-8")

    # Graph to stdout
    capsys.readouterr()
    assert main(["graph", str(tmp_path), "--format", "mermaid"]) == 0
    assert "flowchart LR" in capsys.readouterr().out


def test_cli_lint_exit_codes_for_warnings_and_errors(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "AGENTS.md").write_text(
        "# Agents\nBroken: [Missing](missing.md)\n",
        encoding="utf-8",
    )

    # Warning alone returns 0 normally, 1 with --strict
    assert main(["lint", str(tmp_path)]) == 0
    assert main(["lint", str(tmp_path), "--strict"]) == 1
    capsys.readouterr()

    # Error returns 1 even without --strict
    d = tmp_path / "skills" / "bad"
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text("# Missing frontmatter\n", encoding="utf-8")
    assert main(["lint", str(tmp_path)]) == 1
    assert "SK001" in capsys.readouterr().out


def test_cli_error_handling_for_invalid_arguments(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["lint", str(tmp_path / "nonexistent")]) == 1
    assert "Error:" in capsys.readouterr().err

    assert main(["init", "skill", str(tmp_path)]) == 1
    assert "--name is required" in capsys.readouterr().err


def test_cli_exclude_and_ignore_rule_flags(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "AGENTS.md").write_text(
        "\n".join(f"line {i}" for i in range(15)), encoding="utf-8"
    )
    vendored = tmp_path / "local" / "vendor-skill"
    vendored.mkdir(parents=True)
    (vendored / "SKILL.md").write_text("# Invalid external skill\n", encoding="utf-8")

    # Without --exclude or --ignore-rule, fails strictly
    assert main(["lint", str(tmp_path), "--max-lines", "10", "--strict"]) == 1
    capsys.readouterr()

    # With --exclude local and --ignore-rule CTX001, passes cleanly
    assert (
        main(
            [
                "lint",
                str(tmp_path),
                "--max-lines",
                "10",
                "--exclude",
                "local",
                "--ignore-rule",
                "CTX001",
                "--strict",
            ]
        )
        == 0
    )
    assert "Checked 1 file(s)" in capsys.readouterr().out

    # Index and graph also respect --exclude
    assert main(["index", str(tmp_path), "--exclude", "local"]) == 0
    assert "vendor-skill" not in capsys.readouterr().out
    assert main(["graph", str(tmp_path), "--exclude", "local", "--format", "text"]) == 0
    assert "No named skills found." in capsys.readouterr().out
