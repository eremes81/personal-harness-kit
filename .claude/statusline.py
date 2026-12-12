"""Claude Code status line: right-aligned context window usage.

stdin = session JSON from Claude Code, COLUMNS = terminal width.
"""
import json
import os
import re
import sys
import unicodedata

RIGHT_MARGIN = 4  # keep clear of the built-in spacing so the line never wraps
BAR_WIDTH = 10
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def display_width(text):
    plain = ANSI_RE.sub("", text)
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in plain)


def fmt_tokens(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".replace(".0M", "M")
    if n >= 1000:
        return f"{round(n / 1000)}k"
    return str(n)


def build(data):
    ctx = data.get("context_window") or {}
    pct = ctx.get("used_percentage")
    size = ctx.get("context_window_size") or 0
    usage = ctx.get("current_usage") or {}
    used = sum(int(usage.get(k) or 0) for k in
               ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))

    if pct is None:
        return "\x1b[2m컨텍스트 --\x1b[0m"

    pct = float(pct)
    color = "\x1b[32m" if pct < 50 else "\x1b[33m" if pct < 80 else "\x1b[31m"
    filled = min(BAR_WIDTH, int(pct * BAR_WIDTH / 100))
    bar = "█" * filled + "░" * (BAR_WIDTH - filled)
    text = f"컨텍스트 {color}{bar} {pct:.0f}%\x1b[0m"
    if used and size:
        text += f" \x1b[2m{fmt_tokens(used)}/{fmt_tokens(size)}\x1b[0m"
    return text


def main():
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    try:
        data = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        data = {}

    text = build(data)
    try:
        cols = int(os.environ.get("COLUMNS", "0"))
    except ValueError:
        cols = 0
    pad = cols - RIGHT_MARGIN - display_width(text)
    # leading reset code: if Claude Code trims leading whitespace, the padding still survives
    line = "\x1b[0m" + " " * pad + text if pad > 0 else text
    sys.stdout.buffer.write(line.encode("utf-8"))


if __name__ == "__main__":
    main()
