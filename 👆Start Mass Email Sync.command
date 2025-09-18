#!/usr/bin/env bash
# Finder-friendly launcher for the Contact Sync CLI.
# Double-click in Finder to run.

cd "$(dirname "$0")" || exit 1

# Ensure Homebrew paths are available (Apple Silicon + Intel)
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

exec bash "⚠️ Do Not Touch"/scripts/start.sh
