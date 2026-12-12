#!/usr/bin/env python3
# ============================================================================
#  retro_inbox.py  —  오늘(또는 지정일) 회고 수신함에 한 줄 넣는다
# ----------------------------------------------------------------------------
#  대화 기록이 못 잡는 작업 · 결정 · 회의 내용을 사람이 직접 흘려 넣는 채널.
#  그날 일간 회고(retro 스킬 · extract_session_digest.py)가 수신함을 맨 먼저 읽는다.
#
#  사용:  python tools/retro_inbox.py "회의에서 전투 템포 0.8초로 확정"
#         python tools/retro_inbox.py 2026-01-05 "어제 빠뜨린 외부 작업"
#         python tools/retro_inbox.py            (오늘 수신함 보기)
#  저장:  <메모리 폴더>/retro/daily/inbox/YYYY-MM-DD.md
#  의존성: 표준 라이브러리만.
# ============================================================================
from __future__ import annotations

import io
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as fm  # noqa: E402

if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    date = datetime.now().strftime("%Y-%m-%d")
    if args and re.fullmatch(r"\d{4}-\d{2}-\d{2}", args[0]):
        date = args.pop(0)
    inbox = fm.memory_dir() / "retro" / "daily" / "inbox"
    target = inbox / f"{date}.md"
    if not args:
        print(f"📥 {date} 수신함:\n" + target.read_text(encoding="utf-8") if target.exists() else f"📥 {date} 수신함 비어 있음 ({target})")
        return 0
    inbox.mkdir(parents=True, exist_ok=True)
    line = " ".join(args)
    with target.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"- ({datetime.now():%H:%M}) {line}\n")
    print(f"✅ {date} 수신함에 추가: {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
