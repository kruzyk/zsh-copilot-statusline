#!/usr/bin/env bash
#
# GitHub Copilot CLI Statusline — entry point
# Delegates to the Python renderer which inherits stdin from this process.
#
# Copilot CLI contract:
#   stdin  → JSON payload  (context_window, cost, cwd, …)
#   stdout ← one line of text (ANSI colours supported)
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "${SCRIPT_DIR}/_renderer.py"
