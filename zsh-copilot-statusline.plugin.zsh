# zsh-copilot-statusline
#
# A ZSH plugin that wires up the GitHub Copilot CLI experimental statusline
# feature — no Oh-My-Posh or any other renderer required.
#
# Usage (with Znap):
#   znap source kruzyk/zsh-copilot-statusline
#
# After sourcing, run once to configure ~/.copilot/settings.json:
#   copilot_statusline_setup
#
# Then restart Copilot CLI:
#   /restart

# ── Locate the plugin's own directory (works with Znap, antidote, zinit …) ──
_ZSH_COPILOT_SL_DIR="${0:A:h}"

# ── Public: path to the statusline script ────────────────────────────────────
# Exported so callers / tests can inspect it.
export ZSH_COPILOT_STATUSLINE_SCRIPT="${_ZSH_COPILOT_SL_DIR}/scripts/statusline.sh"

# ── copilot_statusline_setup ──────────────────────────────────────────────────
# Updates ~/.copilot/settings.json to:
#   • set statusLine.command  → this plugin's script
#   • enable the STATUS_LINE feature flag
#   • set experimental: true
#
# Safe to run multiple times — existing settings are preserved / merged.
function copilot_statusline_setup() {
    local script_path="${ZSH_COPILOT_STATUSLINE_SCRIPT}"
    local settings_file="${HOME}/.copilot/settings.json"

    if [[ ! -x "${script_path}" ]]; then
        chmod +x "${script_path}"
    fi

    mkdir -p "${HOME}/.copilot"

    python3 - "${script_path}" "${settings_file}" << 'PYEOF'
import json, os, sys

script_path   = sys.argv[1]
settings_file = sys.argv[2]

try:
    with open(settings_file) as fh:
        settings = json.load(fh)
except (FileNotFoundError, json.JSONDecodeError):
    settings = {}

# Merge statusLine block (non-destructive)
settings["statusLine"] = {
    "type":    "command",
    "command": script_path,
    "padding": 1,
}

# Enable STATUS_LINE feature flag, preserving any other enabled flags
ff = settings.setdefault("feature_flags", {})
enabled = ff.setdefault("enabled", [])
if "STATUS_LINE" not in enabled:
    enabled.append("STATUS_LINE")

settings["experimental"] = True

with open(settings_file, "w") as fh:
    json.dump(settings, fh, indent=2)
    fh.write("\n")

print(f"✓  Copilot statusline configured.")
print(f"   settings : {settings_file}")
print(f"   command  : {script_path}")
print()
print("   Run /restart inside Copilot CLI to apply the changes.")
PYEOF
}

# ── copilot_statusline_test ───────────────────────────────────────────────────
# Pipes a sample payload through the renderer so you can verify colours/layout
# without opening Copilot CLI.
function copilot_statusline_test() {
    local cwd="${1:-${PWD}}"
    python3 - "${ZSH_COPILOT_STATUSLINE_SCRIPT}" "${cwd}" << 'PYEOF'
import json, subprocess, sys

script = sys.argv[1]
cwd    = sys.argv[2]

sample = {
    "cwd": cwd,
    "context_window": {
        "current_context_tokens":       123456,
        "displayed_context_limit":      200000,
        "current_context_used_percentage": 61.7,
    },
    "cost": {
        "total_duration_ms":   754000,
        "total_lines_added":   42,
        "total_lines_removed":  8,
    },
}

result = subprocess.run(
    ["bash", script],
    input=json.dumps(sample),
    capture_output=True,
    text=True,
)
print(result.stdout)
if result.stderr:
    print(f"stderr: {result.stderr}", file=sys.stderr)
PYEOF
}
