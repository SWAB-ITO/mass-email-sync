#!/usr/bin/env bash
set -euo pipefail

echo "== Contact Sync Doctor =="

OS="$(uname -s)"
echo "OS: $OS"

if [[ "$OS" == "Darwin" ]]; then
  if command -v brew >/dev/null 2>&1; then
    echo "Homebrew: OK ($(brew --prefix))"
  else
    echo "Homebrew: MISSING — install from https://brew.sh"
  fi
fi

if command -v python3 >/dev/null 2>&1; then
  PYV="$(python3 -V 2>&1)"
  echo "python3: OK ($PYV)"
else
  echo "python3: MISSING — install via Homebrew or system package manager"
fi

if [[ -x .venv/bin/python ]]; then
  echo ".venv: found"
  source .venv/bin/activate
  if python -c "import requests, rich" >/dev/null 2>&1; then
    echo "deps: requests, rich — OK"
  else
    echo "deps: missing — run 'bash \"⚠️ Do Not Touch\"/scripts/start.sh'"
  fi
else
  echo ".venv: missing — run 'bash \"⚠️ Do Not Touch\"/scripts/start.sh'"
fi

echo "Sessions folder path: 🔄 Sync Sessions/"
exit 0
