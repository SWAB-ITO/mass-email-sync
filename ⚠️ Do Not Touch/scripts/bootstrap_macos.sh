#!/usr/bin/env bash
set -euo pipefail

# Bootstrap the project on macOS using Homebrew and a Python venv.
# Usage: bash scripts/bootstrap_macos.sh [--dev]

DEV=0
for arg in "$@"; do
  case "$arg" in
    --dev) DEV=1 ;;
    *) echo "Unknown option: $arg" && exit 2 ;;
  esac
done

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "This script is intended for macOS (Darwin). Use install.sh instead." >&2
  exit 1
fi

# Check Xcode Command Line Tools (non-fatal if missing)
if ! xcode-select -p >/dev/null 2>&1; then
  echo "Xcode Command Line Tools not found. Installing is recommended: xcode-select --install"
fi

# Ensure Homebrew is installed
if ! command -v brew >/dev/null 2>&1; then
  cat <<EOT
Homebrew is not installed. Please install it first:
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
Then re-run: bash scripts/bootstrap_macos.sh ${DEV:+--dev}
EOT
  exit 1
fi

echo "[brew] Ensuring required formulae are installed via Brewfile..."
brew bundle --file "$(dirname "$0")/Brewfile"

PYTHON_BIN="$(command -v python3 || true)"
if [[ -z "${PYTHON_BIN}" ]]; then
  echo "python3 not found after brew install. Check Homebrew and PATH." >&2
  exit 1
fi

echo "[venv] Creating/updating .venv using: ${PYTHON_BIN}"
"${PYTHON_BIN}" -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip

if [[ ${DEV} -eq 1 ]]; then
  echo "[pip] Installing dev dependencies..."
  pip install -r "$(dirname "$0")/requirements-dev.txt"
else
  echo "[pip] Installing runtime dependencies..."
  pip install -r "$(dirname "$0")/requirements.txt"
fi

echo "[ok] Bootstrap complete. Activate venv with: source .venv/bin/activate"
echo "[ok] Run the CLI with: bash start.sh"
