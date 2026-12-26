#!/usr/bin/env python3
"""open_items_line.py — SessionStart 훅: 남은 일 대장(<메모리>/open_items/)의 열린 항목을 한 줄로 알린다.

어디서 도나: Claude Code · OpenAI Codex · Gemini CLI · Grok Build 의 SessionStart (retro_check.py 와 같은 규약)
무엇을 하나: 상태가 open · waiting 인 항목을 사람별로 세고, 우선 표시(priority: high) → 오래된 순으로 세 개 이름을 보인다.
             열린 항목이 없거나 대장 폴더가 없으면 아무것도 내지 않는다.
왜: 남은 일은 인계 · 회고 문서 끝에 적으면 그 문서를 열어야만 보인다. 세션을 열 때마다 보여야 묵지 않는다.
안전: 무슨 일이 있어도 exit 0. 판정 · 편집은 tools/open_items.py 가 한다(이 훅은 읽기만 한다).
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

PROJECT_KEY = os.environ.get("CLAUDE_MEMORY_PROJECT_KEY", "<프로젝트 키>")
OWNERS = {"me": "내 판단", "ai": "AI 몫", "check": "직접 확인"}


def memory_dir() -> Path:
    """retro_check.py 와 같은 순서 — HARNESS_MEMORY_DIR → 키트 memory/ → 열린 폴더 memory/ → 전역 설치 위치."""
    env = os.environ.get("HARNESS_MEMORY_DIR")
    if env:
        return Path(env).expanduser()
    # 전역 설치에서는 tools/ 와 hooks/ 가 같은 폴더 아래에 있다.
    root = Path(__file__).resolve().parents[1]
    bases = [root if root == (Path.home() / ".claude").resolve() else root.parent]
    for var in ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR"):
        if os.environ.get(var):
            bases.append(Path(os.environ[var]))
    bases.append(Path.cwd())
    for base in bases:
        if (base / "memory" / "_jit_manifest.json").exists():
            return base / "memory"
    return Path.home() / ".claude" / "projects" / PROJECT_KEY / "memory"


def head(path: Path) -> dict:
    """머리말의 한 줄짜리 key: value 만 읽는다(이 훅에 필요한 것은 그것뿐)."""
    text = path.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
    out = {}
    for line in (m.group(1).splitlines() if m else []):
        k, sep, v = line.partition(":")
        if sep and not line.startswith(" "):
            out[k.strip()] = v.strip().strip("\"'")
    return out


def main() -> None:
    try:
        if not sys.stdin.isatty():
            sys.stdin.buffer.read()
    except Exception:
        pass
    base = memory_dir() / "open_items"
    if not base.is_dir():
        return
    rows = [h for h in (head(p) for p in sorted(base.glob("*.md")) if p.name != "README.md")
            if h.get("status") in ("open", "waiting")]
    if not rows:
        return
    counts: dict[str, int] = {}
    for h in rows:
        o = h.get("owner", "")
        w = OWNERS.get(o) or (o[6:] if o.startswith("other:") else o or "담당 없음")
        counts[w] = counts.get(w, 0) + 1
    rows.sort(key=lambda h: (0 if h.get("priority") == "high" else 1, h.get("created", ""), h.get("name", "")))
    parts = " · ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
    line = f"[남은 일] 열린 {len(rows)}: {parts} · 먼저 볼 것 = {' · '.join(h.get('name', '') for h in rows[:3])}"
    high = [h.get("name", "") for h in rows if h.get("priority") == "high"]
    if high:
        line += f" · 🔴우선 = {' · '.join(high[:3])}"
    line += "  (목록 = python tools/open_items.py list · 닫기 = close <이름> --by <근거>)"
    sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": line}},
                                ensure_ascii=False))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    try:
        main()
    except Exception as e:  # noqa: BLE001
        sys.stderr.write(f"[open_items_line] 건너뜀: {e}\n")
    sys.exit(0)
