#!/usr/bin/env bash
set -euo pipefail

# Cross-platform installer. On macOS, uses Homebrew; on Linux, expects python3/venv.
# Usage: bash scripts/install.sh [--dev]

DEV=0
for arg in "$@"; do
  case "$arg" in
    --dev) DEV=1 ;;
    *) echo "Unknown option: $arg" && exit 2 ;;
  esac
done

OS="$(uname -s)"
case "$OS" in
  Darwin)
    bash "$(dirname "$0")/bootstrap_macos.sh" ${DEV:+--dev}
    ;;
  Linux)
    # Generic Linux path: ensure python3 and venv module
    PYTHON_BIN="$(command -v python3 || true)"
    if [[ -z "${PYTHON_BIN}" ]]; then
      echo "python3 not found. Install it via your package manager (e.g., apt, dnf) and re-run." >&2
      exit 1
    fi
    "${PYTHON_BIN}" -m venv .venv
    source .venv/bin/activate
    python -m pip install --upgrade pip
    REQ_DIR="$(dirname "$0")"
    if [[ ${DEV} -eq 1 ]]; then
      pip install -r "${REQ_DIR}/requirements-dev.txt"
    else
      pip install -r "${REQ_DIR}/requirements.txt"
    fi
    echo "[ok] Linux install complete. Activate venv with: source .venv/bin/activate"
    ;;
  *)
    echo "Unsupported OS: $OS" >&2
    exit 1
    ;;
esac
