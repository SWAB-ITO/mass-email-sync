# 🦋 Givebutter Contact Sync v2

Simple, safe, repeatable semester contact sync. CSV in, CSV out, full audit.

## Non‑Technical

### How This Works
- You run a small app that reads your exported contacts CSV and a list of new emails, then safely prepares a fresh upload file for Givebutter.
- Each run is a “session”. Sessions live in `🔄 Sync Sessions/<YourSession>/` with clear, emoji‑named folders. Your data and results live there.
- All the technical bits live in `⚠️ Do Not Touch/` so you don’t have to worry about them.

### How To Use This
Option A (macOS, easiest)
- Double‑click `👆Start Mass Email Sync.command` (right‑click → Open if prompted by macOS).
- When asked, choose a session name. The tool creates `🔄 Sync Sessions/<Session>/…` for you.
- Prepare inputs (before or when prompted):
  - Put your Givebutter export in `🔄 Sync Sessions/<Session>/📥 Inputs/📦 Full Export/contacts_export.csv`.
  - Put your new emails in `🔄 Sync Sessions/<Session>/📥 Inputs/✉️ New Emails/emails.csv`.
  - See tiny working samples in `🔄 Sync Sessions/Example Sync/📥 Inputs/`.
- Optional: Enable Dry Run when asked to simulate everything (no API calls) and preview results.
- Follow the prompts. When done, open:
  - `📄 Results/Upload_to_Givebutter.csv` (upload this at givebutter.com)
  - `📄 Results/session_report.md` (summary)
  - `📄 Results/🧾 Audit/…` (archived + preserved details)

Option B (Terminal)
- Run `bash "⚠️ Do Not Touch"/scripts/start.sh` and follow the same steps as above.

### When Something Goes Wrong
- “No CSV found”: Put files into the exact folders under `📥 Inputs/` and try again.
- API key errors: Verify the key in Givebutter → Integrations → API Keys. Dry Run doesn’t need a key.
- Logs & report: Check `🔄 Sync Sessions/<Session>/🧾 Logs/` and `📄 Results/session_report.md`.
- Resume a session: Start the app again and choose “resume”.
- Zero contacts to archive: Confirm your “current tags” match what’s in the export.

## Technical

### How It Works (Details)
- Archive‑first: Identify placeholder contacts (F.XX.N / L.XX.N) with target tags, archive them, preserve real contacts, and generate a clean upload CSV.
- Phases: Setup → Data Analysis → Archive Operation → Results.
- Dual‑header CSV parsing: accepts either “Givebutter Contact ID” or “Contact ID”, and “Primary Email” or “Email”.
- Dry Run: configurable in‑CLI or via `--dry-run`. Skips API calls, shows a banner, and simulates archive successes.
- Safety: confirmation before destructive steps, checkpoints to resume, detailed logs and audit CSVs. No secrets stored in the repo.

### Setup & Development
- macOS users can just double‑click the launcher or run `bash "⚠️ Do Not Touch"/scripts/start.sh`.
- Tooling lives in `⚠️ Do Not Touch/scripts/`:
  - Install: `make -f "⚠️ Do Not Touch"/scripts/Makefile install`
  - Dev tools: `make -f … install-dev`
  - Run: `make -f … run`
  - Lint/format/test: `make -f … lint|format|test`
- Dependencies: Python 3, `requests`, `rich` (installed automatically by the scripts). macOS bootstraps Python via Homebrew.

### Repository Layout
```
mass-email-sync/
├── README.md                        # This file
├── sync.py                          # CLI entry
├── 👆Start Mass Email Sync.command  # Finder launcher
├── 🔄 Sync Sessions/                # Your data + results (Example Sync included)
└── ⚠️ Do Not Touch/                 # Backend; do not edit
    ├── code/                        # App modules, utils, templates
    └── scripts/                     # Start/install scripts, Brewfile, Makefile, requirements
```

---
Built for SWAB UGA with ❤️  — simple to run, safe by default, easy to audit.
