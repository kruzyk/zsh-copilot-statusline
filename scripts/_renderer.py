#!/usr/bin/env python3
"""
GitHub Copilot CLI Statusline — ZSH-native renderer (no Oh-My-Posh required).

Copilot sends a JSON payload on stdin with keys:
  cwd, context_window, cost
We parse it and write one ANSI-coloured line to stdout.
"""

import json
import os
import sys

# ── ANSI helpers ──────────────────────────────────────────────────────────────

RESET = "\033[0m"


def seg(text: str, fg: str = "97", bg_rgb: tuple | None = None) -> str:
    """Return text wrapped in ANSI SGR codes."""
    codes = [fg]
    if bg_rgb:
        codes.append(f"48;2;{bg_rgb[0]};{bg_rgb[1]};{bg_rgb[2]}")
    return f"\033[{';'.join(codes)}m{text}{RESET}"


# Segment colour palette (mirrors the Oh-My-Posh theme from the reference gist)
ORANGE = (255, 165,   0)
GREEN  = (108, 163,  94)
BLUE   = (  1, 132, 188)
PURPLE = (161,  16, 140)
RED    = (200,  50,  50)


# ── Value formatters ──────────────────────────────────────────────────────────

def fmt_tokens(v) -> str:
    """Format a raw token count as a human-readable string (e.g. 123.5k)."""
    if v is None:
        return "?"
    v = float(v)
    if v >= 1_000_000:
        return f"{v / 1_000_000:.1f}m"
    if v >= 1_000:
        return f"{v / 1_000:.1f}k"
    return str(int(v))


def fmt_duration(ms) -> str:
    """Convert milliseconds to HH:MM:SS."""
    if ms is None or float(ms) <= 0:
        return "00:00:00"
    total = int(float(ms) / 1000)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def make_gauge(pct, width: int = 10) -> str:
    """Return a Unicode block-character gauge string."""
    if pct is None:
        return "░" * width
    bounded = max(0, min(100, round(float(pct))))
    filled = int(bounded / (100 / width))
    return "█" * filled + "░" * (width - filled)


def gauge_colour(pct) -> tuple:
    """Shift colour green → orange → red as the context window fills up."""
    if pct is None:
        return GREEN
    p = float(pct)
    if p < 60:
        return GREEN
    if p < 80:
        return ORANGE
    return RED


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    payload = sys.stdin.read()

    try:
        data = json.loads(payload)
    except (json.JSONDecodeError, ValueError):
        # Graceful fallback — never crash inside Copilot
        print("GitHub Copilot", end="", flush=True)
        return

    ctx  = data.get("context_window") or {}
    cost = data.get("cost") or {}
    cwd  = data.get("cwd") or os.getcwd()

    current_tokens = ctx.get("current_context_tokens")
    context_limit  = ctx.get("displayed_context_limit")
    context_pct    = (
        ctx.get("current_context_used_percentage")
        or ctx.get("used_percentage")
    )
    duration_ms   = cost.get("total_duration_ms")
    lines_added   = int(cost.get("total_lines_added")   or 0)
    lines_removed = int(cost.get("total_lines_removed") or 0)

    ctx_str     = f"{fmt_tokens(current_tokens)}/{fmt_tokens(context_limit)}"
    gauge_str   = make_gauge(context_pct)
    dur_str     = fmt_duration(duration_ms)
    changes_str = f"+{lines_added}/-{lines_removed}" if (lines_added or lines_removed) else ""

    parts: list[str] = []

    # ── Folder name — gives visual context for which repo Copilot is in ──────
    folder = os.path.basename(cwd.rstrip("/")) if cwd else ""
    if folder:
        parts.append(seg(f"  {folder} ", "30", ORANGE))

    # ── Context window: tokens used / limit ───────────────────────────────────
    parts.append(seg(f"  ctx {ctx_str} ", "97", GREEN))

    # ── Visual gauge: colour shifts as context fills ──────────────────────────
    parts.append(seg(f" {gauge_str} ", "97", gauge_colour(context_pct)))

    # ── Session duration ──────────────────────────────────────────────────────
    parts.append(seg(f"  ⏱ {dur_str} ", "97", BLUE))

    # ── Line changes (omitted when zero) ─────────────────────────────────────
    if changes_str:
        parts.append(seg(f"  {changes_str} ", "97", PURPLE))

    print("".join(parts), end="", flush=True)


if __name__ == "__main__":
    main()
