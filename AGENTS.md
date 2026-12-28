# AGENTS.md

Project-level instructions for Coding Agents working on `skilllint`.

## Project Overview

`skilllint` is a deterministic, zero-LLM CLI and Python library for validating, indexing, and graphing AI Coding Agent context files (`SKILL.md`, `AGENTS.md`, `CLAUDE.md`).

Core subcommands:
- `lint`: Validate frontmatter, naming, duplicate skills, broken relative links, local paths, secret patterns, and context size.
- `index`: Generate Markdown tables or JSON inventories.
- `graph`: Extract cross-skill references and render Mermaid or plain-text graphs.
- `init`: Scaffold lint-clean `SKILL.md` or `AGENTS.md` templates.

## Project Structure

```text
skilllint/
├── AGENTS.md
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── .pre-commit-config.yaml
├── .github/workflows/ci.yml
├── pyproject.toml
├── uv.lock
├── src/skilllint/
│   ├── __init__.py       # Public API exports
│   ├── models.py         # Document, LinkRef, Issue, LintReport dataclasses
│   ├── discovery.py      # Recursive file discovery & companion resource scanning
│   ├── parser.py         # YAML frontmatter & Markdown link parser (code-fence aware)
│   ├── rules.py          # Deterministic lint rules (SK001-SK007, LN001, SEC001-SEC002, CTX001)
│   ├── index.py          # Markdown & JSON inventory formatters
│   ├── graph.py          # Cross-skill reference graph & Mermaid/text renderers
│   ├── scaffold.py       # SKILL.md & AGENTS.md template generators
│   └── cli.py            # argparse CLI entry point
└── tests/
    ├── test_parser.py
    ├── test_rules.py
    ├── test_graph_index.py
    └── test_cli.py
```

## Development & Quality Commands

```bash
uv sync
uv run pytest -v --cov=skilllint --cov-branch --cov-report=term-missing
uv run ruff check .
uv run ruff format --check .
uv run pre-commit run --all-files
uv run skilllint lint . --strict
uv build
```

## Engineering Rules

- **Minimal runtime dependencies**: Only `PyYAML` is required at runtime; prefer the Python standard library.
- **Deterministic rules only**: Never add subjective prose scoring; ignore fenced code blocks when scanning links/local paths/skill references.
- **Offline tests**: Use `pytest` `tmp_path` fixtures; tests must never depend on network access.
- **Code quality**: Keep `ruff check .`, `ruff format --check .`, `pytest`, and `skilllint lint . --strict` passing before every commit.
