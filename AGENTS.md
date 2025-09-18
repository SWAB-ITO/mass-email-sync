# Repository Guidelines

## Project Structure & Modules
- Root CLI: `sync.py` (entry point).
- Backend: `⚠️ Do Not Touch/` contains
  - `code/` (app logic and utilities)
  - `scripts/` (setup scripts, Makefile, Brewfile, requirements)
- Session outputs: `🔄 Sync Sessions/<SessionName>/` with `📥 Inputs/`, `📄 Results/`, `📌 Checkpoints/`, `🧾 Logs/`.

## Build, Run, and Dev
- Non-technical: `bash '⚠️ Do Not Touch'/scripts/start.sh` (bootstraps venv and runs CLI).
- Dev venv: `python3 -m venv .venv && source .venv/bin/activate`.
- Install deps: `pip install -r '⚠️ Do Not Touch'/scripts/requirements.txt`.
- Run: `python sync.py` (writes to `🔄 Sync Sessions/<SessionName>/`).
- Optional Make targets: `make -f '⚠️ Do Not Touch'/scripts/Makefile run`, `install-dev`, `lint`, `format`.

## Coding Style & Naming
- Python, PEP 8, 4‑space indentation, type hints preferred.
- Naming: `snake_case` for files/functions, `PascalCase` for classes, module files under `core/` in `snake_case.py`.
- Logging uses `code/utils/logging.py`; prefer structured logs over prints (CLI text uses `rich`).
- Optional formatters (not enforced): `black .` and `ruff check .` if installed.

## Testing Guidelines
- No test suite is present yet. If adding tests:
  - Use `pytest`; place tests under `tests/` mirroring `code/` (e.g., `tests/test_csv_processor.py`).
  - Name tests `test_*.py`; aim for coverage of parsing, analysis, and archive decisions.
  - Run: `pytest -q`.

## Commit & Pull Requests
- Commits: concise, imperative subject; include scope when helpful.
  - Recommended style: `feat:`, `fix:`, `refactor:`, `docs:`, `chore:`.
- PRs should include:
  - Clear description, motivation, and before/after behavior.
  - Steps to run (`python sync.py`) and sample artifacts (e.g., `🔄 Sync Sessions/<name>/📄 Results/session_report.md`).
  - Screens/CLI snippets for key output, and any migration notes.
  - Confirm no secrets or PII are included.

## Security & Configuration
- API key is entered at runtime and not stored; never commit keys.
- Treat `🔄 Sync Sessions/` as user data (CSVs, logs, reports). Do not commit it; add to `.gitignore` in consumer repos.
- Review logs before sharing; redact sensitive context.

## Architecture Overview
- Archive‑first, CSV‑driven pipeline: analyze export → archive mass email contacts via `api_client`/`archive_engine` → generate upload CSV via `csv_generator` → report via `session_manager`.
# Repository Guidelines

This repository is designed for non‑technical operators. The root stays minimal, the runtime data lives under an emoji‑named sessions folder, and all implementation lives in a clearly marked backend folder.

## Vibe & Principles
- Radical simplicity: double‑click to run; one shell command fallback.
- Clear separation: users see only the launcher and `🔄 Sync Sessions/`; all logic in `⚠️ Do Not Touch/`.
- Legible structure: emoji folder names guide users to the right places.
- Safety first: confirmations for destructive steps, checkpoints, and rich audit logs.
- Durable + portable: Homebrew + venv, pinned requirements, no secrets in repo.

## Structure & Rationale
- Root (user‑visible): `README.md`, `AGENTS.md`, `sync.py`, `👆Start Mass Email Sync.command`
- Sessions: `🔄 Sync Sessions/`
  - `📥 Inputs/` → `📦 Full Export/`, `✉️ New Emails/`
  - `📄 Results/` → `🧾 Audit/`
  - `📌 Checkpoints/`, `🧾 Logs/`
- Backend (do not edit): `⚠️ Do Not Touch/`
  - `code/` (Python modules, utils, templates)
  - `scripts/` (start/install, Makefile, Brewfile, requirements)

Why: Non‑technical users only need a launcher and the sessions folder. Everything else is sequestered so it “just works” across years.

## Build, Run, and Dev
- Non‑technical run: double‑click `👆Start Mass Email Sync.command` or `bash '⚠️ Do Not Touch'/scripts/start.sh`.
- Dev setup: `python3 -m venv .venv && source .venv/bin/activate`.
- Install deps: `pip install -r '⚠️ Do Not Touch'/scripts/requirements.txt`.
- Run CLI: `python sync.py` (writes to `🔄 Sync Sessions/<Session>/`).
- Make targets: `make -f '⚠️ Do Not Touch'/scripts/Makefile run|install-dev|lint|format|test`.

## Experience Design (CLI)
- CSV‑first, archive‑first strategy for reliability and speed.
- Guided 4‑phase flow with Rich UI: setup → analysis → archive → results.
- Confirm dangerous operations; estimate time; checkpoint + resume; generate reports.
- Outputs include `Upload_to_Givebutter.csv`, audit CSVs, and a markdown report.

## Coding Style & Conventions
- Python 3, PEP 8, 4‑space indents, type hints encouraged.
- Modules live in `⚠️ Do Not Touch/code/`; keep emoji folder names unchanged.
- Logging via `code/utils/logging.py`; CLI UI via `code/utils/ui.py`.

## Testing Guidelines
- Use `pytest`. Place tests under `tests/` mirroring `⚠️ Do Not Touch/code/` (e.g., `tests/test_csv_processor.py`).
- Run with `make -f '⚠️ Do Not Touch'/scripts/Makefile test`.

## Commit & PR Guidelines
- Keep root minimal; do not add new root scripts/configs.
- Do not rename `⚠️ Do Not Touch` or `🔄 Sync Sessions` or any emoji subfolders.
- PRs should include: purpose, user impact, and steps to run (`👆Start…` or `bash …/start.sh`).

## Security & Data
- API keys are entered at runtime; never commit secrets.
- `🔄 Sync Sessions/*` is git‑ignored except the `Example Sync/` scaffold.
- Review logs before sharing; redact sensitive info.

## Reuse Playbook (recreate elsewhere)
- Minimal root + two folders: `🔄 Sync Sessions/` (data) and `⚠️ Do Not Touch/` (code + scripts).
- Provide a Finder `.command` that calls `scripts/start.sh` and ensures PATH for Homebrew.
- Keep all deps in `scripts/requirements*.txt`; bootstrap with `install.sh` (macOS uses Homebrew).
- Build CLI with Rich, confirm dangerous actions, emit audit logs and reports, checkpoint long ops.

## Change Audit (current state)
- Replaced `core/` with `⚠️ Do Not Touch/code/`; moved all scripts into `⚠️ Do Not Touch/scripts/`.
- Single sessions root: `🔄 Sync Sessions/` with emoji subfolders and `Example Sync/` scaffold.
- Finder launcher added; README and paths updated; `.gitignore` excludes session data.

Agent note: Keep backend code in `⚠️ Do Not Touch/code/`, scripts in `⚠️ Do Not Touch/scripts/`, and preserve the emoji structure. When adding deps, update `scripts/requirements*.txt` and `scripts/Makefile` accordingly.
