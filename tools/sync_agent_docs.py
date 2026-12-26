#!/usr/bin/env python3
# ============================================================================
#  sync_agent_docs.py  —  CLAUDE.md 를 AGENTS.md · GEMINI.md 로 복사(사본 동기화)
# ----------------------------------------------------------------------------
#  도구마다 세션 시작 때 읽는 지침 파일 이름이 다르다.
#    - Claude Code                         → CLAUDE.md (원본)
#    - OpenAI Codex · Grok Build · Cursor 등 → AGENTS.md
#    - Gemini CLI                          → GEMINI.md
#  CLAUDE.md 하나만 고치고 이 스크립트로 사본을 만든다.
#  사본 끝에는 .claude/skills/ 의 스킬 목록을 붙인다. Claude Code 는 스킬을 스스로 찾지만,
#  다른 도구는 이 목록을 보고 SKILL.md 를 읽어 따른다.
#
#  실행:   python tools/sync_agent_docs.py          (사본 갱신)
#          python tools/sync_agent_docs.py --check  (어긋났는지만 확인, 어긋나면 exit 1)
#  의존성: 파이썬 표준 라이브러리만.
# ============================================================================
from __future__ import annotations

import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "CLAUDE.md"
SKILLS = ROOT / ".claude" / "skills"
MIRRORS = {
    "AGENTS.md": "OpenAI Codex · Grok Build · Cursor 등 AGENTS.md 규약을 따르는 도구",
    "GEMINI.md": "Gemini CLI",
}
HEADER = (
    "<!-- 자동 생성 사본입니다. 원본은 CLAUDE.md 입니다. {who} 가 세션 시작 때 읽습니다.\n"
    "     고치려면 CLAUDE.md 를 고친 뒤  python tools/sync_agent_docs.py  를 실행하세요. -->\n\n"
)


def skill_list() -> str:
    rows = []
    for md in sorted(SKILLS.glob("*/SKILL.md")):
        text = md.read_text(encoding="utf-8")
        m = re.search(r"^description:\s*(.+)$", text, re.M)
        desc = (m.group(1).strip().strip('"') if m else "")[:160]
        rows.append(f"- `{md.parent.name}` — `.claude/skills/{md.parent.name}/SKILL.md` · {desc}")
    if not rows:
        return ""
    return ("\n\n## 스킬 (이 폴더 안)\n\n"
            "요청이 아래 스킬 설명과 맞으면, 작업 전에 그 SKILL.md 를 읽고 절차를 따른다.\n\n"
            + "\n".join(rows) + "\n")


def render(name: str) -> str:
    return HEADER.format(who=MIRRORS[name]) + SOURCE.read_text(encoding="utf-8").rstrip("\n") + "\n" + skill_list()


def sync(check_only: bool = False) -> list[str]:
    stale = []
    for name in MIRRORS:
        target = ROOT / name
        wanted = render(name)
        current = target.read_text(encoding="utf-8") if target.exists() else None
        if current != wanted:
            stale.append(name)
            if not check_only:
                with target.open("w", encoding="utf-8", newline="\n") as f:
                    f.write(wanted)
    return stale


def main(argv: list[str] | None = None) -> int:
    if sys.platform == "win32":
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        except Exception:
            pass
    check = "--check" in (argv if argv is not None else sys.argv[1:])
    stale = sync(check_only=check)
    if check:
        print("어긋난 사본: " + (", ".join(stale) if stale else "없음"))
        return 1 if stale else 0
    print("갱신한 사본: " + (", ".join(stale) if stale else "없음(이미 최신)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
