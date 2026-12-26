#!/usr/bin/env python3
# ============================================================================
#  retro_check.py  —  SessionStart 훅: 회고가 밀렸으면 세션 시작 시 알림
# ----------------------------------------------------------------------------
#  어디서 도나: Claude Code · OpenAI Codex · Gemini CLI · Grok Build 의 SessionStart
#  (네 도구 모두 같은 stdin/stdout 규약 — inject_memory.py 머리말 참조)
#  무엇을 하나 (책 "루프 엔지니어링" 장의 실물):
#    - 세션을 시작할 때 retro/ 안의 가장 최근 회고 날짜를 본다.
#    - 마지막 회고가 STALE_DAYS 일 넘게 밀렸으면(또는 하나도 없으면),
#      "회고가 밀렸습니다 — 지금 한 장 남기시겠어요?"를 컨텍스트로 주입한다.
#
#  왜:
#    - 회고는 하네스가 스스로 자라는 '연료'인데, "시간 날 때"로 두면 안 한다.
#    - 세션 시작 때 한 번 찔러 주면 루프가 실제로 굴러간다. (수동 폴더 → 자동 루프)
#
#  안전: 무슨 일이 있어도 exit 0. retro/ 가 없으면 조용히 종료.
# ============================================================================
from __future__ import annotations

import io
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

# [집 PC 이식 2026-09-12] 키트는 <kit>/.claude/hooks/ 기준이라 parents[2]가 키트 루트였다.
# 집은 ~/.claude/hooks/ 라 같은 식이 상위 폴더를 가리켜 조용히 죽는다.
# 회고 실체 경로를 직접 지정한다. (경로 안 맞으면 훅은 조용히 죽는다)
CLAUDE_ROOT = Path(__file__).resolve().parents[1]
PROJECT_KEY = os.environ.get("CLAUDE_MEMORY_PROJECT_KEY", "<프로젝트 키>")  # ~/.claude/projects/ 아래 메모리 폴더 이름


def _memory_dir():
    """메모리 폴더 찾기 — ① 환경변수 HARNESS_MEMORY_DIR ② 이 키트 안의 memory/
    ③ 열린 폴더(CLAUDE_PROJECT_DIR · GEMINI_PROJECT_DIR · 현재 폴더)의 memory/
    ④ 전역 설치: ~/.claude/projects/<CLAUDE_MEMORY_PROJECT_KEY>/memory"""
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


def _atom_path(rel):
    """manifest 의 atom 경로 풀기 — 메모리 폴더 기준 → 파일 이름만 → ~/.claude 기준(전역 설치 manifest)."""
    p = Path(rel)
    if p.is_absolute():
        return p
    mem = _memory_dir()
    for cand in (mem / p, mem / p.name, Path.home() / ".claude" / p):
        if cand.exists():
            return cand
    return mem / p


RETRO_DIR = _memory_dir() / "retro"
STALE_DAYS = 7  # 마지막 회고가 이보다 오래되면 알림


def emit(text: str) -> None:
    """SessionStart 규약대로 additionalContext 주입 후 종료."""
    out = {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": text,
        }
    }
    sys.stdout.write(json.dumps(out, ensure_ascii=False))
    sys.stdout.flush()
    sys.exit(0)


def drain_stdin() -> None:
    """에이전트가 넘긴 stdin JSON 은 쓰지 않지만, 파이프를 비워 둔다(막힘 방지)."""
    try:
        sys.stdin.buffer.read()
    except Exception:
        pass


def main() -> None:
    drain_stdin()
    if not RETRO_DIR.is_dir():
        sys.exit(0)

    # daily/ 와 weekly/ 안의 회고 .md 중 가장 최근 수정 시각을 찾는다.
    # (파일명 형식이 달라도 수정 시각으로 보면 견고하다.)
    md_files = list((RETRO_DIR / "daily").glob("*.md")) + list((RETRO_DIR / "weekly").glob("*.md"))
    md_files = [f for f in md_files if f.name != ".gitkeep"]

    now = datetime.now()
    if not md_files:
        return emit(
            "[회고 알림] 아직 작성된 회고가 없습니다. 이 하네스는 회고로 자랍니다 — "
            "괜찮으시면 지금 이번 주 회고를 한 장 남기자고 제안하세요(retro/weekly/)."
        )

    # [집 PC 2026-09-12] mtime 만 보면 「파일명은 7월인데 오늘 손댄」 회고를 최신으로 오인한다.
    # 저자 교훈 「FS mtime 은 사료가 아니다」(2026-08-21). 파일명의 날짜를 1순위로 쓰고,
    # 파싱이 안 되는 이름만 mtime 으로 폴백한다.
    def stamp(f):
        m = re.search(r"(20\d{2})-(\d{2})-(\d{2})", f.name)
        if m:
            try:
                return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                pass
        m = re.search(r"(20\d{2})-W(\d{2})", f.name)      # 주간 회고 2026-W14
        if m:
            try:
                return datetime.fromisocalendar(int(m.group(1)), int(m.group(2)), 7)
            except ValueError:
                pass
        return datetime.fromtimestamp(f.stat().st_mtime)

    newest = max(md_files, key=stamp)
    days = (now - stamp(newest)).days
    if days >= STALE_DAYS:
        return emit(
            f"[회고 알림] 마지막 회고가 약 {days}일 전입니다(가장 최근: {newest.name}). "
            "반복되는 교훈을 규칙으로 승격할 시점입니다 — 사용자에게 이번 주 회고를 "
            "1줄로 제안하세요. (밀렸다고 다그치지 말고 가볍게.)"
        )
    # 최근에 했으면 아무 것도 하지 않는다(조용히 종료).
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(0)
