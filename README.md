# skilllint

A lightweight, **deterministic**, zero-LLM CLI and Python library for validating, indexing, and mapping AI Coding Agent context files (`SKILL.md`, `AGENTS.md`, and `CLAUDE.md`).

## Why skilllint?

Modern repositories increasingly rely on `AGENTS.md`, `CLAUDE.md`, and modular `SKILL.md` files for Coding Agents (Claude Code, Codex, Cursor, Antigravity, Gemini CLI). While prose quality is subjective, structural and hygiene mistakes break agent workflows deterministically:

- Malformed YAML frontmatter, missing `name`/`description`, or duplicate skill names;
- Broken relative links to companion `references/`, `templates/`, or `docs/` files after refactoring;
- Accidentally committed local absolute paths (`C:\Users\...`, `/Users/...`) or secret tokens;
- Large multi-skill repositories where contributors cannot easily see all skills or how they hand off to one another.

`skilllint` catches these deterministic issues locally or in CI with a single runtime dependency (`PyYAML`) and zero external services.

## Core Features

| Subcommand | Description |
| --- | --- |
| `skilllint lint <path>` | Run deterministic rules across all `SKILL.md`, `AGENTS.md`, and `CLAUDE.md` files (`--format text\|json`, `--strict`, `--max-lines`, `--exclude`, `--ignore-rule`). |
| `skilllint index <path>` | Generate a Markdown table or JSON inventory of all discovered agent guides, skills, resource counts, and token estimates (`--exclude`). |
| `skilllint graph <path>` | Extract cross-skill references (backticks, `skill://...`, and bare hyphenated skill names) and render a Mermaid `flowchart LR` or text adjacency summary (`--exclude`). |
| `skilllint init <skill\|agents> <path>` | Scaffold a lint-clean `SKILL.md` or `AGENTS.md` template. |

### Built-in Lint Rules

| Rule | Severity | Description |
| --- | --- | --- |
| `SK001` | error | `SKILL.md` missing YAML frontmatter or containing invalid/unterminated YAML. |
| `SK002` | error | Missing or empty required frontmatter field `name`. |
| `SK003` | error | Missing or empty required frontmatter field `description`. |
| `SK004` | warning | Skill `name` is not lowercase kebab-case (`a-z`, `0-9`, `-`) or exceeds 64 chars. |
| `SK005` | warning | Skill `name` does not match its parent directory name. |
| `SK006` | error | Duplicate skill `name` across multiple `SKILL.md` files in the same scan root. |
| `SK007` | warning | `SKILL.md` has an empty Markdown instruction body. |
| `LN001` | warning | Broken relative Markdown file link (target does not exist on disk). |
| `SEC001` | warning | Hardcoded local user path (`C:\Users\...`, `/Users/...`, `/home/...`) outside code fences. |
| `SEC002` | error | Potential secret/token pattern (GitHub PAT, `sk-...`, AWS key, private key header). |
| `CTX001` | warning | Document exceeds recommended line budget (default: `500` lines). |

## Installation

Requires **Python 3.11+**.

### From Source (with `uv`)

```bash
git clone https://github.com/TouchingFish444/skilllint.git
cd skilllint
uv sync
uv run skilllint --help
```

### From Built Wheel (GitHub Release or `uv build`)

```bash
pip install skilllint-0.2.0-py3-none-any.whl
skilllint --help
```

## Quick Start Example

Create a compliant agent guide and skill, then lint, index, and graph them:

```bash
# 1. Scaffold AGENTS.md and a SKILL.md
skilllint init agents ./demo-repo --name demo-repo
skilllint init skill ./demo-repo/skills --name binary-triage --description "Survey an unknown binary before deep analysis."

# 2. Validate strictly (warnings fail with exit code 1; optionally exclude dirs or ignore rules)
skilllint lint ./demo-repo --strict
skilllint lint ./demo-repo --exclude local --ignore-rule CTX001

# 3. Generate a Markdown index
skilllint index ./demo-repo --format md

# 4. Generate a Mermaid dependency graph
skilllint graph ./demo-repo --format mermaid
```

Sample output of `skilllint lint ./demo-repo --strict`:

```text
Checked 2 file(s) (1 skill(s), 1 agent guide(s)): 0 error(s), 0 warning(s).
```

## Development & Testing

```bash
# Install runtime + dev dependencies from uv.lock
uv sync

# Run offline automated test suite with statement & branch coverage
uv run pytest -v --cov=skilllint --cov-branch --cov-report=term-missing

# Static lint & format checks
uv run ruff check .
uv run ruff format --check .

# Install and run pre-commit hooks
uv run pre-commit install
uv run pre-commit run --all-files

# Build Wheel and sdist
uv build
```

See [CONTRIBUTING.md](./CONTRIBUTING.md) for contribution guidelines.

## Coding Agent Usage

This project was developed with assistance from Antigravity (Gemini) for architecture prototyping, module implementation, test generation, and documentation drafting. Every design decision (deterministic rule boundaries, zero-LLM scope, modular package layout), all 15 offline unit/CLI tests, Ruff/pre-commit checks, real-world skill scans, isolated wheel installation, and GitHub Actions CI runs were independently reviewed and verified locally and on GitHub.

## License

MIT License — see [LICENSE](./LICENSE).
