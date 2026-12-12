"""SessionStart 훅 — 이 세션의 R&R 역할 한 줄 주입 (2026-09-28, 정본 memory/rnr.md).
CLAUDE_ROLE 환경변수(세션 실행 스크립트가 설정)로 역할을 안다. matcher 없이 등록해 compact 뒤에도 다시 실린다.
항상 exit 0."""
import json, os, sys
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
try:  # stdin JSON 은 쓰지 않지만 파이프는 비워 둔다
    if not sys.stdin.isatty():
        sys.stdin.buffer.read()
except Exception:
    pass
_lines = []
role = (os.environ.get("CLAUDE_ROLE") or "").strip()
if role == "집허브":
    _lines.append("[역할] 이 세션 = 집허브 — 공유 색인(MEMORY.md·rnr.md·manifest·회고 색인/주간/월간·전역 스킬/명령/훅/settings)의 유일한 쓰기 주체이자 다른 PC 교신 창구. 책 원고·책 atom은 집필 세션 몫. 정본 memory/rnr.md")
elif role:
    _lines.append(f"[역할] 이 세션 = {role} — memory/rnr.md 의 해당 역할 소유 범위만 쓴다. 공유 색인은 집허브 몫.")
else:
    _lines.append("[역할] 이 세션 = 일반 집 세션(집 단발, 책 요청을 받으면 집필) — 공유 색인(MEMORY.md·manifest·회고 색인·전역 스킬/훅)은 집허브가 없고 이 세션 혼자일 때만 쓴다. 역할 밖 요청은 주인 세션에 한 줄로 넘기고 「넘겼습니다」. 정본 memory/rnr.md")
# 네 도구 공통 규약: stdout JSON 의 hookSpecificOutput.additionalContext
sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                     "additionalContext": "\n".join(_lines)}}, ensure_ascii=False))
