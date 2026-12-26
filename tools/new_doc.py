#!/usr/bin/env python3
# ============================================================================
#  new_doc.py  —  레이어 문서를 머리말 틀에 맞춰 만든다 (SCHEMA.md §6)
# ----------------------------------------------------------------------------
#  사용:
#    python tools/new_doc.py <layer> <name> "<제목>" [--parent <문서>] [--refs a,b] [--status draft|confirmed]
#  예:
#    python tools/new_doc.py L2 reminder "알림 사양" --parent L1_rules
#      → docs/L2_reminder.md (파일 이름 앞에 L2_ 를 붙인다. 이미 붙어 있으면 그대로)
#  본문은 레이어마다 정해진 절로 시작하고, 첫 절은 언제나 「의도」다.
#  이미 있는 파일은 덮어쓰지 않는다. 만든 뒤 lint_docs.py 와 doc_index.py 를 돌린다.
# ============================================================================
from __future__ import annotations

import argparse
import io
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as fm  # noqa: E402

if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

SECTIONS = {
    "L0": ["의도", "바뀌지 않는 것", "하지 않는 것", "판단 기준"],
    "L1": ["의도", "규칙", "공식 · 값", "예외"],
    "L2": ["의도", "범위", "구조", "규칙", "열린 질문"],
    "L3": ["의도", "흐름", "데이터", "예외 처리", "확인 방법"],
    "meta": ["의도", "내용"],
}
NAME_RX = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def main() -> int:
    ap = argparse.ArgumentParser(description="레이어 문서 만들기")
    ap.add_argument("layer", choices=list(SECTIONS))
    ap.add_argument("name", help="영문 · 숫자 · _ · - (L0 ~ L3 은 앞에 L<n>_ 가 붙는다)")
    ap.add_argument("title", help="사람이 읽는 제목")
    ap.add_argument("--parent", default="", help="바로 위 레이어 문서 이름")
    ap.add_argument("--refs", default="", help="근거로 삼는 문서 이름들(쉼표로 구분)")
    ap.add_argument("--status", default="draft", choices=["draft", "confirmed"])
    a = ap.parse_args()

    name = a.name
    if not NAME_RX.fullmatch(name):
        print(f"❌ 이름은 영문 · 숫자 · _ · - 만 씁니다: {name}")
        return 1
    m = re.match(r"^(L\d)_", name)
    if a.layer != "meta":
        if m and m.group(1) != a.layer:
            print(f"❌ 이름 접두 {m.group(1)} 가 레이어 {a.layer} 와 다릅니다")
            return 1
        if not m:
            name = f"{a.layer}_{name}"

    docs = fm.docs_dir()
    existing = {p.stem for p in fm.doc_files(docs)}
    refs = [r.strip() for r in a.refs.split(",") if r.strip()]
    for n in ([a.parent] if a.parent else []) + refs:
        if n not in existing:
            print(f"❌ 없는 문서를 가리킵니다: {n}  (있는 문서: {', '.join(sorted(existing)) or '없음'})")
            return 1
    path = docs / f"{name}.md"
    if path.exists():
        print(f"❌ 이미 있습니다: {path}")
        return 1

    today = date.today().isoformat()
    title = a.title.replace('"', "'")    # 머리말 따옴표가 깨지지 않게
    head = ["---", f"name: {name}", f'title: "{title}"', f"layer: {a.layer}", f"status: {a.status}",
            "version: 0.1", f"created: {today}", f"updated: {today}"]
    if a.parent:
        head.append(f"parent: {a.parent}")
    if refs:
        head.append(f"refs: [{', '.join(refs)}]")
    head.append("---")
    body = [f"# {a.title}", ""]
    for s in SECTIONS[a.layer]:
        body += [f"## {s}", "", ""]
    docs.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(head + [""] + body).rstrip() + "\n")
    print(f"✅ 만들었습니다: {path}")
    print("   다음: python tools/lint_docs.py  →  python tools/doc_index.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
