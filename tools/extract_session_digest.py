#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
extract_session_digest.py — 특정 날짜의 Claude Code 세션 로그(jsonl)에서
user 발화 + assistant 텍스트 요지만 추출해 작은 다이제스트로 출력.

claude -p가 11MB jsonl을 직접 탐색하다 폭주하는 문제를 막기 위해,
스크립트가 미리 가볍게 발췌해서 프롬프트로 넘긴다.

사용: python tools/extract_session_digest.py 2026-06-07
대화 기록 폴더 = 환경변수 CLAUDE_TRANSCRIPT_DIR → ~/.claude/projects/<CLAUDE_MEMORY_PROJECT_KEY>
→ 지금 폴더에 해당하는 기록 폴더(Claude Code 규칙: 영숫자 · '-' 밖의 글자를 '-' 로) 순서로 찾는다.
수신함 = 메모리 폴더의 retro/daily/inbox/YYYY-MM-DD.md (tools/retro_inbox.py 로 한 줄씩 넣는다).
출력: stdout (작업 흐름 요약 텍스트)
"""
import io, json, sys, glob, os, re
from pathlib import Path
from datetime import datetime

if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

if len(sys.argv) < 2:
    print("usage: extract_session_digest.py YYYY-MM-DD", file=sys.stderr); sys.exit(1)
target = sys.argv[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as _fm  # noqa: E402
MEM = _fm.memory_dir()


def _transcript_dir():
    env = os.environ.get("CLAUDE_TRANSCRIPT_DIR")
    if env:
        return os.path.expanduser(env)
    root = os.path.expanduser("~/.claude/projects")
    cands = []
    if os.environ.get("CLAUDE_MEMORY_PROJECT_KEY"):
        cands.append(os.path.join(root, os.environ["CLAUDE_MEMORY_PROJECT_KEY"]))
    cands.append(os.path.join(root, re.sub(r"[^A-Za-z0-9-]", "-", os.getcwd())))
    cands.append(str(MEM.parent))
    for c in cands:
        if glob.glob(os.path.join(c, "*.jsonl")):
            return c
    return cands[0]


proj = _transcript_dir()

# ── B: mtime 대신 "줄 단위 timestamp"로 해당 날짜 판정 ──
# mtime == 날짜 방식은 (1)자정을 넘겨 끝난 세션 (2)디스크 flush 지연 (3)그 뒤
# 한 번 더 건드린 파일을 놓친다. jsonl 각 줄의 ISO timestamp를 보고
# 그 날짜의 줄이 하나라도 있으면 포함한다(진행 중 세션도 잡힘).
# mtime이 target±1일인 파일만 후보로 좁혀 스캔 비용을 억제.
def line_has_target_date(path, tgt):
    try:
        mt = datetime.fromtimestamp(os.path.getmtime(path))
    except OSError:
        return False
    tgt_dt = datetime.strptime(tgt, "%Y-%m-%d")
    # mtime이 대상일 이전이면 그 날짜 줄이 있을 수 없음(파일은 append-only)
    if mt.date() < tgt_dt.date():
        return False
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if f'"{tgt}T' in line or f'"{tgt} ' in line:
                    return True
    except OSError:
        return False
    return False

files = []
for f in glob.glob(os.path.join(proj, "*.jsonl")):
    mt = datetime.fromtimestamp(os.path.getmtime(f)).strftime("%Y-%m-%d")
    if mt == target or line_has_target_date(f, target):
        files.append(f)

# ── A: 사람이 직접 흘려넣는 inbox(도구가 못 잡는 작업·진행 중 세션·결정) ──
inbox_path = os.path.join(str(MEM), "retro", "daily", "inbox", f"{target}.md")
inbox_text = ""
if os.path.isfile(inbox_path):
    try:
        with open(inbox_path, encoding="utf-8", errors="replace") as fh:
            inbox_text = fh.read().strip()
    except OSError:
        inbox_text = ""

if not files and not inbox_text:
    print(f"(해당 날짜 {target} 세션 로그·inbox 없음)"); sys.exit(0)

def text_of(content):
    if isinstance(content, str): return content
    if isinstance(content, list):
        return " ".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")
    return ""

users, assists = [], []
for f in sorted(files, key=os.path.getmtime):
    with open(f, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try: d = json.loads(line)
            except: continue
            t = d.get("type"); m = d.get("message", {})
            if not isinstance(m, dict): continue
            c = text_of(m.get("content", "")).strip().replace("\n", " ")
            if not c: continue
            # 노이즈 제거: 도구 알림·json·시스템/슬래시 명령·세션 연속 안내
            low = c.lower()
            noise_markers = (
                "base directory for this skill", "this session is being continued",
                "local-command", "command-name", "command-message", "command-args",
                "caveat:", "system-reminder",
            )
            if c.startswith("{") or c.startswith("<") or any(nm in low for nm in noise_markers):
                continue
            if t == "user" and not c.startswith("●") and not c.startswith("Caveat"):
                users.append(c[:200])
            elif t == "assistant":
                assists.append(c[:160])

# user 발화는 작업 지시의 핵심 → 다 보존, assistant는 앞부분만 샘플
print(f"# {target} 세션 다이제스트 ({len(files)}개 로그, user {len(users)}건)\n")
print("> 출처 표기 안내: 회고 본문 '오늘 작업' 항목에 출처를 괄호로 단다 — "
      "(Claude Code)=세션 로그 발췌, (수동)=inbox 직접 기록. "
      "도구 출처가 섞이면 어디서 한 작업인지 한눈에 보이게.\n")

# ── A: inbox를 맨 앞에 주입 — 도구가 못 잡는 작업·진행 중 세션·결정을 사람이 직접 기록한 것. 최우선 근거.
if inbox_text:
    print("## 📥 사용자 직접 기록 — 출처: 수동 (inbox, 세션 로그에 안 남은 작업/결정, 최우선 반영)")
    print(inbox_text)
    print()

print("## 사용자 지시·발화 흐름 — 출처: Claude Code 세션")
seen = set()
for u in users:
    key = u[:40]
    if key in seen: continue
    seen.add(key)
    print(f"- {u}")
print(f"\n## assistant 작업 요지 — 출처: Claude Code 세션 (샘플 {min(len(assists),25)}건)")
for a in assists[:25]:
    print(f"- {a}")
