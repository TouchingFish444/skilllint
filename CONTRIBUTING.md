# Contributing to skilllint

Thank you for considering contributing to `skilllint`!

## Development Setup

```bash
git clone https://github.com/TouchingFish444/skilllint.git
cd skilllint
uv sync
uv run pre-commit install
```

## Coding & Testing Guidelines

- Keep all lint rules **deterministic** and avoid subjective natural-language scoring.
- Add offline unit tests under `tests/` using `pytest`'s `tmp_path` fixture for any new rule, parser feature, or CLI flag.
- Before opening a Pull Request, run the full local check suite:

```bash
uv run pytest -v --cov=skilllint --cov-branch --cov-report=term-missing
uv run ruff check .
uv run ruff format --check .
```

## Pull Request Process

1. Create a feature branch from `main` (e.g., `feat/rule-token-budget`).
2. Keep commits focused with clear messages (Conventional Commits preferred).
3. Ensure GitHub Actions CI passes all test, lint, format, and package build checks.
