#!/usr/bin/env python3
# ============================================================================
#  delivery_audit.py  —  주입 훅이 고른 규칙(atom)이 AI 에게 실제로 닿았는지 센다 (읽기 전용)
# ----------------------------------------------------------------------------
#  왜: 훅이 규칙을 「골랐다」와 AI 가 그 규칙을 「받았다」는 다르다. Claude Code 는 훅 하나가 넣는 문맥이
#      10,000자를 넘으면 전체를 파일로 빼고 앞 2,000자 미리보기만 대화에 남긴다
#      (https://code.claude.com/docs/en/hooks — Hook output). 그때 고른 규칙 대부분이 조용히 사라지는데,
#      훅의 기록(_injection_log.txt)에는 「넣었다」고 남는다. 저자의 2026-12-25 실측: 최근 60일 주입 412회 가운데
#      125회(30%)가 미리보기로 바뀌었고, 고른 atom 813개 가운데 361개(44%)가 전달되지 않았다.
#      tools/rule_report.py 는 훅 기록을 읽으므로 이 손실을 볼 수 없다. 이 도구는 도구 쪽 기록(세션 기록)을 읽는다.
#
#  보여 주는 것
#    1 전달   주입 횟수 · 미리보기로 바뀐 횟수 · atom 마다 고른 횟수 / 온전히 전달된 횟수
#    2 훅 건강  세션 시작 훅 가운데 시간 초과로 끊긴 것 · 느린 것(세션을 여는 데 걸리는 시간의 바닥)
#
#  쓰는 법:  python tools/delivery_audit.py [--days 30] [--top 15] [--projects-dir <폴더>] [--json]
#  종료코드: 0 = 보고함(알릴 것이 있어도 0) · 2 = 세션 기록 폴더가 없거나 읽을 기록이 없음 · 인자 오류
#
#  읽는 것과 내놓는 것
#    - Claude Code 세션 기록(~/.claude/projects/**/*.jsonl)과, 미리보기로 바뀔 때 Claude Code 가 저장한 전체 출력 파일.
#      세션 기록에는 대화 전문이 들어 있다. 이 도구는 그 가운데 훅 기록 줄만 읽는다.
#    - 내놓는 것은 atom 이름 · 훅 스크립트 이름 · 횟수 · 시간뿐이다. 프롬프트 글과 atom 본문은 출력하지 않는다.
#    - 아무것도 고치지 않는다. 네트워크를 쓰지 않는다.
#  안 보는 것
#    - 전달된 규칙을 AI 가 지켰는지. Codex · Gemini CLI · Grok Build 의 세션 기록(형식이 다르다).
#    - 저장된 전체 출력 파일이 이미 지워진 주입(미리보기로 바뀐 횟수에는 들어가고 atom 별 표에서는 빠진다).
#  의존성: 표준 라이브러리만.
# ============================================================================
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

BLOCK = re.compile(r"=== \[JIT Inject\] (?:\[팀\] )?(\S+) \(role \w+, score [\d.]+\) ===.*?=== /end \1 ===", re.S)
HEAD = re.compile(r"=== \[JIT Inject\] (?:\[팀\] )?(\S+) \(role ")
SAVED = re.compile(r"Full output saved to: (.+?)\r?\n")
SCRIPT = re.compile(r"([\w.\-]+\.(?:py|ps1|sh|cmd|bat|js|mjs))")


def script_name(command: str) -> str:
    found = SCRIPT.findall(command or "")
    return found[-1] if found else "?"


def scan(files: list, since: float) -> dict:
    r = {"events": 0, "over": 0, "unreadable": 0, "selected": Counter(), "delivered": Counter(),
         "timeouts": Counter(), "start_ms": defaultdict(list), "sessions": 0, "skipped_lines": 0}
    for path in files:
        try:
            handle = path.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        counted = False
        with handle:
            for line in handle:
                if '"hook_' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    r["skipped_lines"] += 1
                    continue
                att = rec.get("attachment") if isinstance(rec, dict) else None
                if not isinstance(att, dict):
                    continue
                stamp = str(rec.get("timestamp") or "")
                if stamp:
                    try:
                        when = time.mktime(time.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S"))
                    except ValueError:
                        when = since
                    if when < since - 86400:      # 기록 시각은 UTC — 하루 여유를 두고 거른다
                        continue
                kind, event = att.get("type"), att.get("hookEvent")
                if kind in ("hook_success", "hook_cancelled") and event == "SessionStart":
                    name = script_name(att.get("command", ""))
                    if att.get("timedOut"):
                        r["timeouts"][name] += 1
                    if isinstance(att.get("durationMs"), (int, float)):
                        r["start_ms"][name].append(att["durationMs"])
                    continue
                if kind != "hook_additional_context" or event != "UserPromptSubmit":
                    continue
                content = att.get("content")
                text = "\n".join(str(x) for x in content) if isinstance(content, list) else str(content or "")
                saved = SAVED.search(text) if "<persisted-output>" in text else None
                if not saved:
                    names = [m.group(1) for m in BLOCK.finditer(text)]
                    if not names:
                        continue                  # 이 키트의 주입 훅이 낸 출력이 아니다
                    r["events"] += 1
                    counted = True
                    for n in names:
                        r["selected"][n] += 1
                        r["delivered"][n] += 1
                    continue
                preview = text.split("Preview (first 2KB):", 1)[-1]
                try:
                    # 세션 기록의 경로를 그대로 따라가면 다른 프로젝트의 파일까지 읽을 수 있다.
                    source = Path(saved.group(1).strip())
                    if not source.is_absolute() or source.anchor.startswith(("//", "\\\\")):
                        raise ValueError
                    source = source.resolve(strict=True)
                    source.relative_to(path.parent.resolve())
                    if source.parent.name != "tool-results" or not source.is_file():
                        raise ValueError
                    full = source.read_text(encoding="utf-8", errors="replace")
                except (OSError, ValueError, RuntimeError):
                    full = ""
                if not full:
                    if HEAD.search(preview):      # 저장 파일은 없지만 미리보기로 이 훅의 출력임은 알 수 있다
                        r["events"] += 1
                        r["over"] += 1
                        r["unreadable"] += 1
                        counted = True
                    continue
                names = [m.group(1) for m in BLOCK.finditer(full)]
                if not names:
                    continue
                r["events"] += 1
                r["over"] += 1
                counted = True
                whole = {m.group(1) for m in BLOCK.finditer(preview)}   # 미리보기 2,000자 안에 통째로 든 것만 전달로 친다
                for n in names:
                    r["selected"][n] += 1
                    if n in whole:
                        r["delivered"][n] += 1
        r["sessions"] += counted
    return r


def report(r: dict, days: int, top: int) -> str:
    out = []
    sel, dlv = sum(r["selected"].values()), sum(r["delivered"].values())
    pct = lambda a, b: f"{100 * a / b:.0f}%" if b else "-"   # noqa: E731
    out.append(f"1. 전달 (최근 {days}일 · 세션 {r['sessions']}개)")
    out.append(f"   주입 {r['events']}회 · 도구 상한(10,000자)을 넘어 미리보기로 바뀜 {r['over']}회 ({pct(r['over'], r['events'])})"
               + (f" · 그중 저장 파일이 지워져 내용을 못 본 것 {r['unreadable']}회" if r["unreadable"] else ""))
    out.append(f"   고른 atom {sel}개 · 온전히 전달 {dlv}개 · 전달 안 됨 {sel - dlv}개 ({pct(sel - dlv, sel)})")
    if r["over"]:
        out.append("   ❌ 미리보기로 바뀐 주입에서는 맨 앞 2,000자만 AI 에게 닿는다. config.max_total_chars 를 9000 이하로 두고"
                   " tools/jit_check.py 8번을 볼 것")
    rows = sorted(r["selected"].items(), key=lambda kv: (kv[1] - r["delivered"][kv[0]], kv[1]), reverse=True)[:top]
    if rows:
        out.append("   atom                              고름  전달  빠짐  전달률")
        for name, n in rows:
            d = r["delivered"][name]
            out.append(f"   {name[:32]:32} {n:5} {d:5} {n - d:5}  {pct(d, n):>5}")
    out.append("")
    slow = sorted(((statistics.median(v), len(v), k) for k, v in r["start_ms"].items()), reverse=True)[:top]
    out.append("2. 세션 시작 훅 (같은 때의 훅은 함께 돌므로 가장 느린 것이 세션을 여는 시간의 바닥이다)")
    if not slow:
        out.append("   기록 없음")
    for med, n, name in slow:
        cut = r["timeouts"].get(name, 0)
        mark = "❌" if cut else "  "
        out.append(f"   {mark} {name[:38]:38} {n:5}회 · 중앙 {med / 1000:5.1f}초" + (f" · 시간 초과로 끊김 {cut}회" if cut else ""))
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="주입된 규칙이 AI 에게 실제로 닿았는지 세션 기록에서 센다(읽기 전용)")
    ap.add_argument("--days", type=int, default=30, help="최근 며칠의 기록을 볼지(기본 30)")
    ap.add_argument("--top", type=int, default=15, help="표마다 보여 줄 줄 수(기본 15)")
    ap.add_argument("--projects-dir", default=str(Path.home() / ".claude" / "projects"),
                    help="Claude Code 세션 기록 폴더(기본 ~/.claude/projects)")
    ap.add_argument("--json", action="store_true", help="집계를 JSON 으로 출력")
    args = ap.parse_args()
    if args.days <= 0 or args.top <= 0:
        ap.error("--days 와 --top 은 1 이상")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    base = Path(args.projects_dir).expanduser()
    if not base.is_dir():
        print(f"[!] 세션 기록 폴더 없음: {base}")
        return 2
    since = time.time() - args.days * 86400
    files = []
    for p in base.rglob("*.jsonl"):
        try:
            if "subagents" not in p.parts and p.stat().st_mtime >= since:
                files.append(p)
        except OSError:
            pass
    if not files:
        print(f"[!] 최근 {args.days}일 안에 바뀐 세션 기록이 없음: {base}")
        return 2
    r = scan(files, since)
    if args.json:
        print(json.dumps({"days": args.days, "sessions": r["sessions"], "events": r["events"], "over_cap": r["over"],
                          "unreadable": r["unreadable"], "selected": dict(r["selected"]), "delivered": dict(r["delivered"]),
                          "session_start_timeouts": dict(r["timeouts"]),
                          "session_start_median_ms": {k: statistics.median(v) for k, v in r["start_ms"].items()}},
                         ensure_ascii=False, indent=2))
    else:
        print(report(r, args.days, args.top))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
