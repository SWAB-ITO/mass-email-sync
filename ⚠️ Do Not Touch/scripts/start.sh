#!/usr/bin/env bash
set -euo pipefail

# Run the CLI, ensuring the virtual environment exists.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${REPO_DIR}"

if [[ ! -x .venv/bin/python ]]; then
  echo "[setup] No virtualenv detected. Running installer..."
  bash "${SCRIPT_DIR}/install.sh"
fi

source .venv/bin/activate
exec python sync.py
