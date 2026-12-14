#!/usr/bin/env python3
# ============================================================================
#  handoff_close.py  —  다 쓴 인계 문서를 근거와 함께 닫고 _completed/ 로 옮긴다
# ----------------------------------------------------------------------------
#  왜: 압축 인계 훅(compact_handoff)이 쓰게 하는 인계 문서는 일이 끝나도 그대로 남아, 다음 세션이 낡은 인계를
#      다시 읽고 끝난 일을 또 한다. 닫을 때는 「무엇으로 끝났나」를 머리말에 적게 하고, 남은 일은 대장
#      (tools/open_items.py)으로 넘긴 뒤 닫게 한다. 다른 인계 · 회고 · 메모리에 옮겨 적기만 한 것은 닫는 근거가 아니다.
#
#  사용:  python tools/handoff_close.py <인계 경로 또는 이름>            (점검만)
#         python tools/handoff_close.py <인계 경로 또는 이름> --apply    (점검 통과 시 _completed/ 로 옮김)
#  이름만 주면 HARNESS_HANDOFF_DIR → ~/.claude/personal/handoffs/ 에서 찾는다.
#
#  닫는 머리말 (넷 가운데 하나):
#    status: resolved    + resolved_by: "<커밋 · 문서 · 확인 결과>"        남은 일이 모두 해결됨
#    status: registered  + registered_in: "open_items/<이름>, …"           남은 일을 대장에 넣음(항목이 실제로 있어야 함)
#    status: closed      + closed_reason: "<더 이상 쓰지 않는 까닭>"
#    status: superseded  + superseded_by: "<대신하는 인계>"
# ============================================================================
from __future__ import annotations

import io
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as fm  # noqa: E402

if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

EVIDENCE = {"resolved": "resolved_by", "registered": "registered_in", "closed": "closed_reason",
            "superseded": "superseded_by"}
ITEM_RX = re.compile(r"open_items/([a-z0-9][a-z0-9_-]{2,79})")


def find(arg: str) -> Path | None:
    p = Path(arg).expanduser()
    if p.is_file():
        return p
    name = arg if arg.endswith(".md") else arg + ".md"
    dirs = [Path(os.environ["HARNESS_HANDOFF_DIR"]).expanduser()] if os.environ.get("HARNESS_HANDOFF_DIR") else []
    dirs.append(Path.home() / ".claude" / "personal" / "handoffs")
    for d in dirs:
        if (d / name).is_file():
            return d / name
    return None


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    apply = "--apply" in sys.argv
    if not args:
        print("사용: python tools/handoff_close.py <인계 경로 또는 이름> [--apply]")
        return 2
    path = find(args[0])
    if path is None:
        print(f"❌ 인계 문서를 찾지 못했습니다: {args[0]}")
        return 1
    meta = fm.read(path) or {}
    status = str(meta.get("status", "")).strip()
    problems = []
    if status not in EVIDENCE:
        problems.append(f"status={status or '(없음)'} — resolved · registered · closed · superseded 가운데 하나를 적어야 닫힙니다")
    else:
        key = EVIDENCE[status]
        ev = str(meta.get(key, "")).strip()
        if not ev:
            problems.append(f"status: {status} 인데 {key} 가 비었습니다 — 무엇으로 끝났는지 적어야 닫힙니다")
        if status == "registered":
            names = ITEM_RX.findall(ev)
            if not names:
                problems.append("registered_in 에 open_items/<이름> 이 없습니다 — 남은 일은 대장에 넣고 그 이름을 적습니다")
            base = fm.open_items_dir(fm.memory_dir())
            for n in names:
                if not (base / f"{n}.md").is_file():
                    problems.append(f"대장에 없는 항목을 가리킵니다: open_items/{n}  ({base})")
    if problems:
        print(f"❌ 아직 닫을 수 없습니다: {path}")
        for p in problems:
            print("   - " + p)
        return 1
    dest = path.parent / "_completed" / path.name
    if not apply:
        print(f"✅ 닫을 수 있습니다: {path}\n   --apply 를 붙이면 {dest} 로 옮깁니다")
        return 0
    if dest.exists():
        print(f"❌ 옮길 자리에 같은 이름이 있습니다: {dest}")
        return 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(path), str(dest))
    print(f"✅ 닫았습니다: {dest}  ({status} · {meta.get(EVIDENCE[status])})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
