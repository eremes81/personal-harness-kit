#!/usr/bin/env python3
# ============================================================================
#  new_atom.py  —  새 atom(.md) 한 장을 SCHEMA.md 꼴로 만들고 MEMORY.md 색인에 한 줄 단다
# ----------------------------------------------------------------------------
#  사용:
#    python tools/new_atom.py feedback report_table_first "보고는 변경 요약 표로 끝낸다" --regex "보고|요약 표"
#    python tools/new_atom.py project side_project_b "사이드 프로젝트 B — 목표·결정" --keywords "프로젝트 B,베타"
#    python tools/new_atom.py feedback pending-retry_rule "재시도는 원인 분리 뒤" --pending
#    python tools/new_atom.py feedback team_review_before_merge "합치기 전 한 명이 읽는다" --regex "합치|병합" --team
#  type = user | feedback | project | reference.  --pending 이면 주입하지 않는 승격 대기 atom.
#  --team 이면 팀 메모리(team_memory/atoms/, SCHEMA.md §8)에 범위 「팀」 · 기본 점수 60 으로 만든다(색인 줄은 달지 않는다).
#  다음:  python tools/build_manifest.py  →  python tools/lint_frontmatter.py
#  의존성: 표준 라이브러리만.
# ============================================================================
from __future__ import annotations

import argparse
import io
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as fm  # noqa: E402

if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

TYPES = ("user", "feedback", "project", "reference")
BODY = {
    "feedback": "# {title}\n\n(규칙 한두 문장)\n\n**Why:** (이 규칙이 생긴 사건 · 이유)\n\n**How to apply:** (언제 · 어떻게 적용하나)\n",
    "project": "# {title}\n\n- 목표:\n- 결정:\n- 진입 파일:\n- 남은 일:\n",
    "user": "# {title}\n\n(사용자 정보 · 선호. 사실만 적는다)\n",
    "reference": "# {title}\n\n- 주소 · 위치:\n- 무엇이 있나:\n",
}


def q(s: str) -> str:
    return '"' + s.replace('"', "'") + '"'


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="새 atom 만들기")
    ap.add_argument("type", choices=TYPES)
    ap.add_argument("name", help="파일 이름 겸 atom 이름(영문 · 숫자 · _ · - · 한글)")
    ap.add_argument("description", help="한 줄 요약")
    ap.add_argument("--regex", default="", help="주입 조건 정규식")
    ap.add_argument("--intent-regex", default=None, help="같은 문장 구간의 작업 의도 조건")
    ap.add_argument("--exclude-regex", default=None, help="같은 문장 구간을 제외하는 조건")
    ap.add_argument("--keywords", default="", help="쉼표로 나눈 키워드(정규식 대신)")
    ap.add_argument("--score", type=float, default=None, help="주입 점수(기본 개인 50 · 팀 60)")
    ap.add_argument("--scope", default=None, help="범위 표기(기본 개인 · --team 이면 팀)")
    ap.add_argument("--pending", action="store_true", help="승격 대기(주입 안 함)")
    ap.add_argument("--team", action="store_true", help="팀 메모리(team_memory/atoms/)에 만든다 — 회고에서 합의한 뒤에만")
    a = ap.parse_args(argv)
    a.score = a.score if a.score is not None else (60 if a.team else 50)
    a.scope = a.scope or ("팀" if a.team else "개인")

    if not re.fullmatch(r"[\w\-가-힣]+", a.name):
        print(f"[!] 이름에 쓸 수 없는 글자가 있습니다: {a.name}")
        return 2
    if a.team:
        team = fm.team_dir()
        if team is None:
            print("[!] 팀 메모리 폴더(team_memory/atoms/)를 찾지 못했습니다(팀 메모리는 기본으로 꺼져 있습니다). "
                  "키트의 examples/team_memory/ 를 프로젝트 루트에 team_memory/ 로 복사하거나 "
                  "HARNESS_TEAM_DIR 로 가리킨 뒤 다시 실행하세요(SCHEMA.md §8).")
            return 2
        mem = team / "atoms"
    else:
        mem = fm.memory_dir()
    path = mem / f"{a.name}.md"
    if path.exists():
        print(f"[!] 이미 있습니다: {path}")
        return 2
    kws = [k.strip() for k in a.keywords.split(",") if k.strip()]
    for key, value in (("intent_regex", a.intent_regex), ("exclude_regex", a.exclude_regex)):
        if value is None:
            continue
        if not (a.regex or kws) or not value.strip() or any(c in value for c in ('"', "\n", "\r")):
            print(f"[!] {key}: 비어 있거나 머리말에 쓸 수 없는 조건, 또는 기본 조건 없음")
            return 2
        try:
            re.compile(value, re.IGNORECASE)
        except re.error as e:
            print(f"[!] {key}: {e}")
            return 2
    lines = ["---", f"name: {a.name}", f"description: {q(a.description)}", f"scope: {a.scope}",
             "metadata:", "  node_type: memory", f"  type: {a.type}", "  originSessionId: <세션 ID>",
             f"  modified: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')}"]
    if a.pending:
        lines.append("status: pending")
    if kws:
        lines.append("keywords: [" + ", ".join(kws) + "]")
    if a.regex or kws:
        lines += ["jit:"] + ([f"  regex: {q(a.regex)}"] if a.regex else []) + [f"  score: {a.score:g}"]
        for key, value in (("intent_regex", a.intent_regex), ("exclude_regex", a.exclude_regex)):
            if value is not None:
                lines.append(f"  {key}: {q(value)}")
    lines += [f"created: {date.today().isoformat()}", "manual_weight: 0", "---", ""]
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + BODY[a.type].format(title=a.description))
    print(f"만듦: {path}")

    index = mem / "MEMORY.md"
    if not a.team and index.exists() and f"({a.name}.md)" not in index.read_text(encoding="utf-8"):
        text = index.read_text(encoding="utf-8")
        line = f"- [{a.description}]({a.name}.md)" + (" — (승격 대기)" if a.pending else "")
        # 다음 제목(## · ### 모두)에서 멈춘다 — `## ` 만 보면 「### 회고」 같은 하위 절 끝에 붙는다
        m = re.search(r"^## 참조 파일\s*\n(?:.*\n)*?(?=^#{1,3} |\Z)", text, re.M)
        if m:
            block = m.group(0).rstrip("\n") + "\n" + line + "\n\n"
            text = text[:m.start()] + block + text[m.end():].lstrip("\n")
        else:
            text = text.rstrip("\n") + "\n\n" + line + "\n"
        with index.open("w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("MEMORY.md 색인에 한 줄 추가")
    print("다음: python tools/build_manifest.py  →  python tools/lint_frontmatter.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
