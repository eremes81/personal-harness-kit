#!/usr/bin/env python3
# ============================================================================
#  rule_report.py  —  규칙(atom)이 실제로 얼마나 주입됐는지 세고, 다시 볼 규칙을 알린다 (읽기 전용)
# ----------------------------------------------------------------------------
#  왜: 주입 훅은 무엇을 넣었는지 _injection_log.txt 에 남기지만 읽는 도구가 없었다. 규칙은 쌓이기만 하고,
#      너무 자주 들어가는 규칙 · 한 번도 안 들어간 규칙 · 서로 어긋날 수 있는 규칙을 알 길이 없었다.
#
#  보여 주는 것
#    1 주입 횟수   규칙마다 횟수 · 마지막 날짜 · 넣은 글자 수(지금 본문 길이 × 횟수로 어림)
#    2 0회 규칙    주입 목록에 있는데 기간 안에 한 번도 안 들어간 규칙
#    3 다시 볼 때  머리말 review_after 날짜가 된 규칙(SCHEMA.md §1). 날짜가 지나도 주입은 계속된다
#    4 충돌 후보   같은 요청에 함께 들어올 수 있는 규칙 짝 — ㉮ 기록에서 함께 들어온 횟수 ㉯ 주입 조건의 낱말이 겹침
#                  늘 들어가는 규칙(regex 가 "." 인 것)과, 한쪽이라도 related 로 서로를 적은 짝은 뺀다
#
#  쓰는 법:  python tools/rule_report.py [--days 30] [--top 10] [--together 3] [--log <파일>]
#  종료코드: 0 = 보고함(알릴 것이 있어도 0) · 2 = 주입 목록이 없거나 읽지 못함 · 인자 오류
#
#  안 보는 것
#    - 두 규칙의 내용이 정말 어긋나는지, 주입된 규칙을 AI 가 지켰는지. 사람이 읽고 정한다.
#    - 아무 규칙도 안 걸린 요청. 훅이 그런 요청은 기록하지 않으므로 「요청 가운데 몇 %」는 낼 수 없다.
#    - 정규식끼리의 겹침 전부. 조건을 | 로 나눈 갈래 중 글자 그대로인 것만 견준다.
#  규칙을 고치거나 지우지 않는다. 기록 속 요청 글(prompt_head)은 출력하지 않는다.
#  의존성: 표준 라이브러리만.
# ============================================================================
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as fm  # noqa: E402

LINE_RE = re.compile(r"^(\S+) \| hits: (.*?) \| prompt_head: ")
META_RE = re.compile(r"[.^$*+?{}\[\]()|\\]")


def log_path() -> Path:
    """훅이 쓰는 자리 — 키트 폴더면 .claude/hooks/, 전역 설치(~/.claude/tools/)면 그 옆 hooks/."""
    base = Path(__file__).resolve().parents[1]
    return (base if base.name == ".claude" else base / ".claude") / "hooks" / "_injection_log.txt"


def read_log(path: Path, since: date) -> tuple[list[tuple[date, list[str]]], int]:
    """([(날짜, 들어간 이름들)], 못 읽은 줄 수). 요청 글에 CR 이 섞여도 줄이 갈라지지 않게 LF 로만 나눈다."""
    rows, bad = [], 0
    for line in path.read_bytes().decode("utf-8", errors="replace").split("\n"):
        if not line.strip():
            continue
        m = LINE_RE.match(line)
        try:
            day = datetime.fromisoformat(m.group(1)).date()
        except (AttributeError, ValueError):
            bad += 1
            continue
        if day >= since:
            rows.append((day, list(dict.fromkeys(m.group(2).split()))))
    return rows, bad


def branches(regex: str) -> list[str]:
    """정규식을 맨 바깥 | 로 나눈다. 괄호 · 대괄호 · 역슬래시 뒤의 | 는 나누지 않는다."""
    out, buf, depth, in_class, i = [], "", 0, False, 0
    while i < len(regex):
        ch = regex[i]
        if ch == "\\":
            buf += regex[i:i + 2]
            i += 2
            continue
        if in_class:
            in_class = ch != "]"
        elif ch == "[":
            in_class = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "|" and depth == 0:
            out.append(buf)
            buf = ""
            i += 1
            continue
        buf += ch
        i += 1
    return out + [buf]


def literals(regex: str) -> set[str]:
    """글자 그대로인 갈래만 소문자로. 역슬래시 + 기호(re.escape 꼴)는 풀고, 정규식 문법이 남으면 뺀다."""
    out = set()
    for b in branches(regex):
        if re.search(r"\\[A-Za-z0-9]", b):
            continue
        if META_RE.search(re.sub(r"\\.", "", b)):
            continue
        word = re.sub(r"\\(.)", r"\1", b).strip().lower()
        if word:
            out.add(word)
    return out


def overlap(a: set[str], b: set[str]) -> list[str]:
    """한쪽 낱말이 다른 쪽 낱말을 품으면, 긴 낱말이 나온 요청에는 둘 다 걸린다. 그 긴 낱말들."""
    return sorted({max(x, y, key=len) for x in a for y in b if x in y or y in x})


def load_rules() -> tuple[dict[str, dict], int]:
    """({기록 속 이름: 규칙}, 본문 상한). 팀 규칙 이름은 훅이 남기는 꼴 그대로 team:<이름>."""
    mem, team = fm.memory_dir(), fm.team_dir()
    rules, cap = {}, None
    for base, prefix in ((mem, ""), (team, "team:")):
        path = base / "_jit_manifest.json" if base else None
        if path is None or not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if cap is None:
            cap = data.get("config", {}).get("max_atom_body", 6000)
        for a in data.get("atoms", []):
            rel = Path(a["path"])
            cands = [base / rel] + ([base / rel.name, Path.home() / ".claude" / rel] if not prefix else [])
            f = next((c for c in cands if c.exists()), None)
            text = f.read_text(encoding="utf-8", errors="replace") if f else ""
            meta = fm.parse(text) or {}
            related = meta.get("related") or []
            regex = str(a.get("regex", ""))
            try:
                always = bool(re.search(regex, "\u241f"))      # 어떤 낱말도 아닌 글자에 걸리면 늘 들어가는 규칙
            except re.error:
                always = False
            rules[prefix + a["name"]] = {
                "name": a["name"], "chars": len(text), "meta": meta, "always": always, "words": literals(regex),
                "related": {str(r) for r in (related if isinstance(related, list) else [related])}}
    return rules, cap or 6000


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="규칙 주입 횟수 · 다시 볼 규칙 · 충돌 후보 보고(읽기 전용)")
    ap.add_argument("--days", type=int, default=30, help="최근 며칠의 기록을 볼지(기본 30)")
    ap.add_argument("--top", type=int, default=10, help="표마다 보여 줄 줄 수(기본 10)")
    ap.add_argument("--together", type=int, default=3, help="함께 들어온 횟수가 이 이상이면 충돌 후보(기본 3)")
    ap.add_argument("--log", type=Path, help="주입 기록 파일(기본: 훅 폴더의 _injection_log.txt)")
    args = ap.parse_args(argv)
    if min(args.days, args.top, args.together) < 1:
        ap.error("--days · --top · --together 는 1 이상이어야 합니다")

    try:
        rules, cap = load_rules()
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"[!] 주입 목록을 읽지 못함: {type(e).__name__}: {e}")
        return 2
    if not rules:
        print(f"[!] 주입 목록이 없거나 비었음: {fm.memory_dir()} — python tools/build_manifest.py")
        return 2

    today = date.today()
    since = today - timedelta(days=args.days - 1)
    log = args.log or log_path()
    has_log = log.is_file()
    rows, bad = read_log(log, since) if has_log else ([], 0)

    def more(n: int) -> None:
        if n > args.top:
            print(f"   … 외 {n - args.top}건 (--top 으로 늘림)")

    # 1. 주입 횟수
    count = Counter(n for _, names in rows for n in names)
    last = {n: day for day, names in sorted(rows, key=lambda r: r[0]) for n in names}
    size = {n: count[n] * min(rules[n]["chars"], cap) for n in count if n in rules}
    total = sum(size.values())
    print(f"1. 주입 횟수   최근 {args.days}일({since} ~ {today}) · 규칙이 들어간 요청 {len(rows)}건 · 약 {total:,}자")
    if not has_log:
        print(f"   기록 파일이 없다 — 훅이 아직 안 돌았거나 log_enabled 가 꺼져 있다 ({log})")
    if bad:
        print(f"   ⚠ 읽지 못한 기록 {bad}줄은 셈에서 뺐다")
    for n, c in sorted(count.items(), key=lambda x: (-x[1], x[0]))[:args.top]:
        note = f"약 {size[n]:,}자({size[n] / total:.0%})" if size.get(n) else "지금 목록 · 파일에 없음"
        print(f"   {c:>4}회  {n}  마지막 {last[n]} · {note}")
    more(len(count))

    # 2. 0회 — 기록이 있을 때만 뜻이 있다
    never = sorted(n for n in rules if n not in count) if rows else []
    print(f"2. 0회 규칙    {len(never)}건 / 목록 {len(rules)}건" + ("" if rows else "  (기간 안 기록이 없어 판단하지 않음)"))
    for n in never[:args.top]:
        made = fm.iso_date(rules[n]["meta"].get("created"))
        print(f"   {n}" + ("  (기간 중에 새로 만든 규칙)" if made and made > since else ""))
    more(len(never))

    # 3. 다시 볼 때
    due = sorted((d, n) for n, r in rules.items() if (d := fm.review_due(r["meta"], today)))
    print(f"3. 다시 볼 때  {len(due)}건" + ("  — 아직 맞으면 review_after 를 뒤로 미루고, 아니면 고치거나 뺀다" if due else ""))
    for d, n in due[:args.top]:
        print(f"   {n}  review_after {d} ({(today - d).days}일 지남)")
    more(len(due))

    # 4. 충돌 후보
    pair = Counter(p for _, names in rows for p in combinations(sorted(names), 2))
    found = []
    for a, b in combinations(sorted(rules), 2):
        ra, rb = rules[a], rules[b]
        if ra["always"] or rb["always"] or rb["name"] in ra["related"] or ra["name"] in rb["related"]:
            continue
        times, words = pair[(a, b)], overlap(ra["words"], rb["words"])
        if times >= args.together or words:
            found.append((-times, a, b, words))
    found.sort()
    print(f"4. 충돌 후보   {len(found)}짝"
          + ("  — 내용이 어긋나는지 읽어 본다. 함께 써도 되면 related 에 적으면 빠진다" if found else ""))
    for neg, a, b, words in found[:args.top]:
        why = [f"함께 {-neg}회"] if neg else []
        why += [f"겹치는 조건: {', '.join(words[:3])}"] if words else []
        print(f"   {a} ↔ {b}  {' · '.join(why)}")
    more(len(found))

    print(f"\n보고: 규칙 {len(rules)}건 · 0회 {len(never)} · 다시 볼 때 {len(due)} · 충돌 후보 {len(found)}  (고친 것 없음)")
    return 0


if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
