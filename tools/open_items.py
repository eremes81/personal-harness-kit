#!/usr/bin/env python3
# ============================================================================
#  open_items.py  —  남은 일 대장: 해결 못 한 남은 일을 항목 하나에 파일 하나로 (SCHEMA.md §7)
# ----------------------------------------------------------------------------
#  왜: 인계 · 회고 끝의 「남은 일」 목록은 다음 세션이 그 문서를 열어야만 보인다. 문서가 쌓이면 남은 일이
#      흩어지고, 「옮겨 적었다」가 「해결했다」처럼 읽힌다. 그래서 남은 일은 대장에 한 파일씩 두고, 세션을 열 때마다
#      사람별 수와 오래된 것을 한 줄로 보인다(.claude/hooks/open_items_line.py). 대장에 넣은 것은 저장이지 해결이 아니다.
#
#  사용:
#    python tools/open_items.py add <name> "<한 줄 내용>" --owner me|ai|check|other:<누구> [--priority high]
#                                [--origin "<생긴 곳>"] [--until "<기다리는 조건>"]
#    python tools/open_items.py wait  <name> --until "<풀리는 조건>"
#    python tools/open_items.py close <name> --by "<근거: 커밋 · 문서 · 확인 결과>" [--drop]
#    python tools/open_items.py list [--owner ai] [--all]
#    python tools/open_items.py check        (머리말 검사, 오류면 exit 1)
#    python tools/open_items.py line         (세션 시작 한 줄)
#  위치: <메모리 폴더>/open_items/  (메모리 폴더 찾는 순서는 frontmatter.memory_dir)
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

OWNERS = {"me": "내 판단", "ai": "AI 몫", "check": "직접 확인"}
STATUSES = {"open", "waiting", "done", "dropped"}
NAME_RX = re.compile(r"[a-z0-9][a-z0-9_-]{2,79}")
DATE_RX = re.compile(r"\d{4}-\d{2}-\d{2}")


def owner_ok(o: str) -> bool:
    return o in OWNERS or (o.startswith("other:") and len(o) > 6)


def owner_word(o: str) -> str:
    return OWNERS.get(o) or (f"{o[6:]}" if o.startswith("other:") else o)


def q(s: str) -> str:
    return '"' + s.replace('"', "'") + '"'


def items(base: Path) -> list[tuple[Path, dict]]:
    if not base.is_dir():
        return []
    return [(p, fm.read(p) or {}) for p in sorted(base.glob("*.md")) if p.name != "README.md"]


def is_open(meta: dict) -> bool:
    return str(meta.get("status", "")).strip() in ("open", "waiting")


def sort_key(meta: dict):
    return (0 if str(meta.get("priority", "")).strip() == "high" else 1, str(meta.get("created", "")), str(meta.get("name", "")))


def write_item(path: Path, meta: dict, body: str) -> None:
    order = ["name", "title", "owner", "status", "priority", "created", "origin", "until", "resolved_by", "closed"]
    lines = ["---"]
    for k in order + [k for k in meta if k not in order]:
        v = meta.get(k)
        if v in (None, ""):
            continue
        lines.append(f"{k}: {q(str(v)) if k in ('title', 'origin', 'until', 'resolved_by') else v}")
    lines.append("---")
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n" + body)


def cmd_add(base: Path, a) -> int:
    if not NAME_RX.fullmatch(a.name):
        print(f"❌ 이름은 영문 소문자 · 숫자 · _ · - 3 ~ 80자: {a.name}")
        return 1
    if not owner_ok(a.owner):
        print(f"❌ owner = me · ai · check · other:<누구> 가운데 하나: {a.owner}")
        return 1
    path = base / f"{a.name}.md"
    if path.exists():
        print(f"❌ 이미 있습니다: {path}")
        return 1
    base.mkdir(parents=True, exist_ok=True)
    meta = {"name": a.name, "title": a.title, "owner": a.owner, "status": "waiting" if a.until else "open",
            "priority": "high" if a.priority == "high" else "", "created": date.today().isoformat(),
            "origin": a.origin, "until": a.until}
    write_item(path, meta, "")
    print(f"✅ 대장에 넣었습니다: {path}  (넣은 것은 저장이지 해결이 아닙니다)")
    return 0


def load_one(base: Path, name: str):
    path = base / f"{name}.md"
    if not path.exists():
        print(f"❌ 없는 항목: {name}")
        return None, None, None
    text = path.read_text(encoding="utf-8")
    _, body = fm.split_doc(text)
    return path, fm.parse(text) or {}, body


def cmd_wait(base: Path, a) -> int:
    path, meta, body = load_one(base, a.name)
    if path is None:
        return 1
    meta.update(status="waiting", until=a.until)
    write_item(path, meta, body)
    print(f"⏸  기다림으로 바꿨습니다: {a.name} — {a.until}")
    return 0


def cmd_close(base: Path, a) -> int:
    path, meta, body = load_one(base, a.name)
    if path is None:
        return 1
    if not a.by.strip():
        print("❌ 닫는 근거(--by)가 비었습니다. 다른 문서에 옮겨 적기만 한 것은 근거가 아닙니다.")
        return 1
    meta.update(status="dropped" if a.drop else "done", resolved_by=a.by, closed=date.today().isoformat())
    write_item(path, meta, body)
    print(f"✅ 닫았습니다: {a.name} ({meta['status']}) — {a.by}")
    return 0


def cmd_list(base: Path, a) -> int:
    rows = [(p, m) for p, m in items(base) if a.all or is_open(m)]
    if a.owner:
        rows = [(p, m) for p, m in rows if str(m.get("owner", "")) == a.owner]
    if not rows:
        print("남은 일 없음")
        return 0
    for p, m in sorted(rows, key=lambda r: sort_key(r[1])):
        flag = "🔴 " if str(m.get("priority", "")) == "high" else ""
        wait = f"  (기다림: {m.get('until')})" if m.get("status") == "waiting" else ""
        print(f"{flag}[{owner_word(str(m.get('owner', '')))}] {p.stem} · {m.get('created', '')} · {m.get('status')} — {m.get('title', '')}{wait}")
    return 0


def check(base: Path) -> list[str]:
    errs = []
    for p, m in items(base):
        rel = p.name
        if not m:
            errs.append(f"[NO-FM]  {rel}")
            continue
        if str(m.get("name", "")) != p.stem:
            errs.append(f"[NAME]   {rel}: name={m.get('name')} ≠ 파일 이름")
        if not str(m.get("title", "")).strip():
            errs.append(f"[REQ]    {rel}: title 없음")
        if not owner_ok(str(m.get("owner", ""))):
            errs.append(f"[OWNER]  {rel}: owner={m.get('owner')} (me · ai · check · other:<누구>)")
        st = str(m.get("status", "")).strip()
        if st not in STATUSES:
            errs.append(f"[STATUS] {rel}: status={st} (open · waiting · done · dropped)")
        if not DATE_RX.fullmatch(str(m.get("created", ""))):
            errs.append(f"[DATE]   {rel}: created={m.get('created')} (YYYY-MM-DD)")
        if st == "waiting" and not str(m.get("until", "")).strip():
            errs.append(f"[UNTIL]  {rel}: waiting 인데 풀리는 조건(until) 없음")
        if st in ("done", "dropped") and not str(m.get("resolved_by", "")).strip():
            errs.append(f"[EVID]   {rel}: {st} 인데 근거(resolved_by) 없음")
        pr = str(m.get("priority", "")).strip()
        if pr not in ("", "high"):
            errs.append(f"[PRIO]   {rel}: priority={pr} (high 또는 비움)")
    return errs


def summary_line(base: Path) -> str:
    rows = [m for _, m in items(base) if is_open(m)]
    if not rows:
        return ""
    counts: dict[str, int] = {}
    for m in rows:
        w = owner_word(str(m.get("owner", "")))
        counts[w] = counts.get(w, 0) + 1
    rows.sort(key=sort_key)
    top = " · ".join(str(m.get("name", "")) for m in rows[:3])
    high = [str(m.get("name", "")) for m in rows if str(m.get("priority", "")) == "high"]
    parts = " · ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
    line = f"[남은 일] 열린 {len(rows)}: {parts} · 먼저 볼 것 = {top}"
    if high:
        line += f" · 🔴우선 = {' · '.join(high[:3])}"
    return line + "  (python tools/open_items.py list)"


def main() -> int:
    ap = argparse.ArgumentParser(description="남은 일 대장")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("name")
    p.add_argument("title")
    p.add_argument("--owner", required=True)
    p.add_argument("--priority", default="")
    p.add_argument("--origin", default="")
    p.add_argument("--until", default="")
    p = sub.add_parser("wait")
    p.add_argument("name")
    p.add_argument("--until", required=True)
    p = sub.add_parser("close")
    p.add_argument("name")
    p.add_argument("--by", required=True)
    p.add_argument("--drop", action="store_true")
    p = sub.add_parser("list")
    p.add_argument("--owner", default="")
    p.add_argument("--all", action="store_true")
    sub.add_parser("check")
    sub.add_parser("line")
    a = ap.parse_args()
    base = fm.open_items_dir(fm.memory_dir())
    if a.cmd == "add":
        return cmd_add(base, a)
    if a.cmd == "wait":
        return cmd_wait(base, a)
    if a.cmd == "close":
        return cmd_close(base, a)
    if a.cmd == "list":
        return cmd_list(base, a)
    if a.cmd == "check":
        errs = check(base)
        for e in errs:
            print("❌ " + e)
        print(f"\n검사: 항목 {len(items(base))}개 · 오류 {len(errs)}  ({base})")
        return 1 if errs else 0
    print(summary_line(base))
    return 0


if __name__ == "__main__":
    sys.exit(main())
