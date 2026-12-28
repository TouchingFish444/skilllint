# AGENTS.md

Project-level instructions for Coding Agents working on `skilllint`.

## Project Overview

`skilllint` is a deterministic, zero-LLM static analysis CLI and Python library for AI Coding Agent context files (`SKILL.md`, `AGENTS.md`, `CLAUDE.md`).

Core capabilities:
1. `lint`: Validate `SKILL.md` YAML frontmatter, naming conventions, duplicate skill names, broken relative file links, hardcoded local paths, leaked secret patterns, and oversized context files.
2. `index`: Generate Markdown tables or JSON inventories of all discovered agent guides and skills.
3. `graph`: Analyze cross-skill references and output Mermaid flowcharts or text adjacency lists.
4. `init`: Scaffold compliant `SKILL.md` or `AGENTS.md` templates.

## Architecture & Coding Standards

- **Target Python**: Python 3.11+, managed with `uv` (`pyproject.toml` + `uv.lock`).
- **Keep dependencies minimal**: Only depend on `PyYAML` at runtime; prefer the Python standard library (`argparse`, `dataclasses`, `json`, `pathlib`, `re`).
- **Modular design**: Separate discovery, parsing, rule evaluation, graph analysis, indexing, scaffolding, and CLI into focused modules under `src/skilllint/`.
- **Determinism**: Never evaluate subjective prose quality; every rule must be deterministic, explainable, and have low false-positive rates (ignore fenced code blocks when scanning links/secrets/skill references).
- **Style**: PEP 8 / Ruff compatible (`line-length = 88`), complete type annotations (`from __future__ import annotations`), concise docstrings on public APIs.
- **Offline tests**: All tests must use temporary fixtures (`tmp_path`) without network access.
