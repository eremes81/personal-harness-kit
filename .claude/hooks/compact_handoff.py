"""Compact handoff: have Claude write a lossless handoff, and commit it, before the conversation is compacted.

Hook modes (stdin = hook JSON):
  gate      Stop, PostToolUse  context close to the auto-compact window -> ask Claude for a handoff; after a
                               closed handoff, ask again (every REASK_TOKENS) only if new instructions arrived
  snapshot  PreCompact         digest + gzip of the transcript segment; never blocks compaction
  resume    SessionStart       after a compaction, point Claude at the handoff or ask for one from the digest
CLI (Claude runs these):
  digest --session SID              write the digest md (user prompts verbatim, edited files, commits), print its path
  done   --session SID --path FILE  check every open U-id is in FILE and FILE is committed, then close the cycle

Idle compaction (200K+ context, ~1 hour idle) gives Claude no turn before it runs, so that path is covered by
snapshot + resume: the handoff is written right after the compaction, from the digest and the saved transcript.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

HOME = Path.home() / ".claude"
STATE_DIR = HOME / "state" / "compact_handoff"
MARGIN_RATIO = 0.15      # ask once this share of the auto-compact window is all that is left
MIN_MARGIN = 30_000
REASK_TOKENS = 50_000    # ask again only after this much more context if the first ask was not closed with `done`
KEEP_DAYS = 60           # prune transcript segments this tool wrote
KST = dt.timezone(dt.timedelta(hours=9))
ONE_M_RE = re.compile(r"claude-(fable|opus-5|sonnet-5|haiku-5-5|opus-4-[789])")
CMD_RE = re.compile(r"<command-name>(.*?)</command-name>(?:.*?<command-args>(.*?)</command-args>)?", re.S)
BASE64_RE = re.compile(r"[A-Za-z0-9+/=\s]+")
COMMIT_CMD_RE = re.compile(r"\b(svn(\.exe)?[\"']?\s+(commit|ci)|git\s+commit)\b")
# svn prints the first in English, the second under a Korean locale (cp949 text often arrives garbled)
REV_RES = (re.compile(r"Committed revision (\d+)"), re.compile(r"커밋된 리비전\s*(\d+)"))
CD_RE = re.compile(r"(?:^|[;&|]\s*)cd\s+(?:/d\s+)?[\"']?([A-Za-z]:[\\/][^\"'&;|\n]*|/[a-zA-Z]/[^\"'&;|\s]*)")
EDIT_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
# records logged as user turns that the user did not write: command output, background task notices
NOT_PROMPTS = ("<local-command-stdout>", "<local-command-stderr>", "<bash-stdout>", "<bash-stderr>",
               "<task-notification>", "[Request interrupted")
# a cross-session message that arrives while Claude is idle is logged as an isMeta user record with this prefix
CROSS_PREFIX = "Another Claude session sent a message:"
ANSWER_RE = re.compile(r"^(?:Your questions have been answered|The user answered|User has answered your questions):\s*"
                       r"(.*?)(?:\.\s*(?:You can now continue|Read the answers carefully).*)?$", re.S)
SAME_EVENT_SECONDS = 2   # identical text logged twice this close together is one event; later repeats are kept
SCRIPT = Path(__file__).resolve().as_posix()
# 회사 프로젝트(팀 저장소) 인계 위치와 팀 스크립트 — 환경변수로 지정
TEAM_REPO = os.environ.get("COMPACT_HANDOFF_TEAM_REPO", "")
COMMIT_RULES = os.environ.get("COMPACT_HANDOFF_COMMIT_RULES", f"{TEAM_REPO}/commit_rules.md")
HANDOFF_NOTE = os.environ.get("COMPACT_HANDOFF_NOTE_SCRIPT", f"{TEAM_REPO}/scripts/handoff_note.py")
# 닫기 도구: 지정 → 팀 저장소 → 키트의 tools/handoff_close.py (팀 저장소 없이 쓰는 개인 설치에서도 실제로 있는 도구를 가리키게)
_KIT_CLOSE = Path(__file__).resolve().parents[2] / "tools" / "handoff_close.py"
HANDOFF_CLOSE = os.environ.get("COMPACT_HANDOFF_CLOSE_SCRIPT") or (
    f"{TEAM_REPO}/scripts/handoff_close.py" if TEAM_REPO
    else _KIT_CLOSE.as_posix() if _KIT_CLOSE.is_file() else "")


# ---------- small helpers ----------

def read_payload():
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    try:
        return json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        return {}


def emit(event, text):
    sys.stdout.write(json.dumps(
        {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}, ensure_ascii=True))


def now_kst():
    return dt.datetime.now(KST)


def epoch(ts):
    try:
        return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return 0.0


def kst(ts):
    t = epoch(ts)
    return dt.datetime.fromtimestamp(t, KST).strftime("%Y-%m-%d %H:%M") if t else "?"


def fence(text):
    n = max([len(m) for m in re.findall(r"`{3,}", text)] + [2]) + 1
    return f"{'`' * n}text\n{text}\n{'`' * n}"


def id_range(ids):
    return f"U{ids[0]['n']}~U{ids[-1]['n']}" if len(ids) > 1 else f"U{ids[0]['n']}" if ids else "-"


# ---------- state ----------

def state_path(sid):
    return STATE_DIR / f"{sid}.json"


def load_state(sid):
    try:
        return json.loads(state_path(sid).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"session": sid, "covered": [], "handoffs": [], "snapshots": []}


def save_state(st):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    p = state_path(st["session"])
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def baseline(st, prompts, boundaries):
    """First contact with a session: prompts before its latest earlier compaction count as already handed off."""
    if "baseline" in st:
        return
    n = boundaries[-1] if boundaries else 0
    st["baseline"] = n
    st["covered"] = sorted(set(st["covered"]) | {p["uuid"] for p in prompts[:n]})


def find_transcript(sid, st):
    t = st.get("transcript")
    if t and Path(t).exists():
        return Path(t)
    hits = list((HOME / "projects").glob(f"*/{sid}.jsonl"))
    if not hits:
        sys.exit(f"transcript not found for session {sid}")
    return hits[0]


# ---------- context size ----------

def parse_tokens(v):
    if v is None or v == "auto":
        return None
    if isinstance(v, (int, float)):
        return int(v)
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([kKmM]?)\s*", str(v))
    if not m:
        return None
    unit = m.group(2).lower()
    return int(float(m.group(1)) * (1000 if unit == "k" else 1_000_000 if unit == "m" else 1))


def compact_window(model):
    """Token count at which auto-compaction runs (env > per-model setting > top-level setting > model default)."""
    m = (model or "").lower()
    if os.environ.get("CLAUDE_CODE_DISABLE_1M_CONTEXT") == "1":
        ctx = 200_000
    else:
        ctx = 1_000_000 if ("[1m]" in m or ONE_M_RE.search(m)) else 200_000
    w = parse_tokens(os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW"))
    if w is None:
        try:
            s = json.loads((HOME / "settings.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            s = {}
        per_model = (s.get("modelSettings") or {}).get(m.split("[")[0]) or {}
        w = parse_tokens(per_model.get("autoCompactWindow")) or parse_tokens(s.get("autoCompactWindow"))
    if w is None:
        w = 967_000 if ctx == 1_000_000 else ctx
    w = min(max(w, 100_000), ctx)
    pct = parse_tokens(os.environ.get("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"))
    if pct and 0 < pct < 100:  # can only lower the point where compaction runs
        w = int(w * pct / 100)
    return w


def last_context(transcript):
    """(tokens, model) of the newest main-thread API response; postTokens right after a compaction."""
    size = os.path.getsize(transcript)
    chunk = 2_000_000
    while True:
        start = max(0, size - chunk)
        with open(transcript, "rb") as f:
            f.seek(start)
            lines = f.read().split(b"\n")
        if start:
            lines = lines[1:]
        for line in reversed(lines):
            if b"compact_boundary" in line:
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if o.get("subtype") == "compact_boundary":
                    return int((o.get("compactMetadata") or {}).get("postTokens") or 0), None
            elif b'"assistant"' in line and b'"usage"' in line:
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                msg = o.get("message") or {}
                if o.get("type") != "assistant" or o.get("isSidechain") or msg.get("model") == "<synthetic>":
                    continue
                u = msg.get("usage") or {}
                return sum(int(u.get(k) or 0) for k in
                           ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")), msg.get("model")
        if start == 0 or chunk >= 64_000_000:
            return 0, None
        chunk *= 4


def threshold(window):
    return window - max(int(window * MARGIN_RATIO), MIN_MARGIN)


# ---------- transcript scan ----------

def prompt_text(content):
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        blocks = [b for b in content if isinstance(b, dict)]
        if any(b.get("type") == "tool_result" for b in blocks):
            return ""
        text = "\n".join((b.get("text") or "") if b.get("type") == "text" else "[이미지 첨부]"
                         for b in blocks if b.get("type") in ("text", "image"))
    else:
        return ""
    text = text.strip()
    if text.startswith(NOT_PROMPTS):
        return ""
    if text.startswith("<bash-input>"):
        return "! " + text[len("<bash-input>"):].split("</bash-input>")[0].strip()
    if text.startswith(("<command-name>", "<command-message>")):
        m = CMD_RE.search(text)
        if m:
            text = f"{m.group(1).strip()} {(m.group(2) or '').strip()}".strip()
    return text


def commit_rev(content):
    if isinstance(content, list):
        content = "\n".join(b.get("text") or "" for b in content if isinstance(b, dict))
    content = content or ""
    for rx in REV_RES:
        revs = rx.findall(content)
        if revs:
            return "r" + revs[-1]
    lines = content.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == "Committing transaction...":
            for nxt in lines[i + 1:i + 3]:
                m = re.search(r"(\d+)\.\s*$", nxt)
                if m:  # garbled cp949 message: the revision number still survives
                    return "r" + m.group(1)
    g = re.search(r"^\[[^\]\s]+ ([0-9a-f]{7,40})\]", content, re.M)
    return g.group(1) if g else None


def result_text(content):
    if isinstance(content, list):
        content = "\n".join(b.get("text") or "" for b in content if isinstance(b, dict))
    return content or ""


def scan(transcript):
    """Main-thread user prompts, edited files, commits, and the prompt index at each compaction boundary.

    Prompts = typed or queued user turns, answers given in the question dialog, and messages from other sessions.
    A commit whose output shows no revision (output discarded) keeps rev None; resolve_commits fills it from SVN.
    """
    prompts, edits, commits, boundaries = [], {}, [], []
    pending, asks, last_seen = {}, set(), {}
    with open(transcript, "rb") as f:
        for line in f:
            if not (b'"user"' in line or b"queued_command" in line or b'"tool_use"' in line
                    or b"compact_boundary" in line):
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if o.get("isSidechain"):
                continue
            t, ts, found = o.get("type"), o.get("timestamp") or "", []
            if t == "system" and o.get("subtype") == "compact_boundary":
                boundaries.append(len(prompts))
            elif t == "user" and o.get("isMeta"):
                content = (o.get("message") or {}).get("content")
                if isinstance(content, str) and content.startswith(CROSS_PREFIX):
                    found.append((content[len(CROSS_PREFIX):].strip(), o.get("uuid")))
            elif t == "user" and not (o.get("isCompactSummary") or o.get("isVisibleInTranscriptOnly")):
                content = (o.get("message") or {}).get("content")
                found.append((prompt_text(content), o.get("uuid")))
                for b in content if isinstance(content, list) else []:
                    if not (isinstance(b, dict) and b.get("type") == "tool_result"):
                        continue
                    tid = b.get("tool_use_id")
                    if tid in pending:
                        cmd, start, cwd = pending.pop(tid)
                        commits.append({"rev": commit_rev(b.get("content")), "ts": ts, "start": start,
                                        "cmd": cmd, "cwd": cwd})
                    elif tid in asks:
                        m = ANSWER_RE.match(result_text(b.get("content")).strip())
                        if m:
                            found.append(("[질문 창 답] " + m.group(1).strip(), f"{o.get('uuid')}:{tid}"))
            elif t == "attachment" and (o.get("attachment") or {}).get("type") == "queued_command":
                found.append((prompt_text(o["attachment"].get("prompt") or ""), o.get("uuid")))
            elif t == "assistant":
                for b in (o.get("message") or {}).get("content") or []:
                    if not isinstance(b, dict) or b.get("type") != "tool_use":
                        continue
                    name, inp = b.get("name"), b.get("input") or {}
                    path = inp.get("file_path") or inp.get("notebook_path")
                    if name in EDIT_TOOLS and path:
                        e = edits.setdefault(path, {"tools": [], "count": 0, "ts": ts})
                        e["count"] += 1
                        e["ts"] = ts
                        if name not in e["tools"]:
                            e["tools"].append(name)
                    elif name in ("Bash", "PowerShell") and COMMIT_CMD_RE.search(inp.get("command") or ""):
                        pending[b.get("id")] = ((inp.get("command") or "").strip(), ts, o.get("cwd"))
                    elif name == "AskUserQuestion":
                        asks.add(b.get("id"))
            for text, uid in found:
                if not text:
                    continue
                prev = last_seen.get(text)
                # the same event logged twice (queued prompt + plain record); a real repeat ("ㅇㅇ" again) is kept
                if prev and abs(epoch(ts) - prev[0]) < SAME_EVENT_SECONDS:
                    continue
                p = {"n": len(prompts) + 1, "uuid": uid or hashlib.md5(f"{ts}|{text}".encode("utf-8")).hexdigest(),
                     "ts": ts, "text": text}
                if prev:
                    p["repeat_of"] = prev[1]
                last_seen[text] = (epoch(ts), p["n"])
                prompts.append(p)
    return prompts, edits, commits, boundaries


# ---------- SVN ----------

def svn_root(path):
    p = Path(path).resolve()
    for d in (p, *p.parents):
        if (d / ".svn").is_dir():
            return d
    return None


def bash_path(p):
    """/d/repo/x (Git Bash) -> D:/repo/x"""
    m = re.match(r"^/([a-zA-Z])(/.*)?$", p.strip())
    return f"{m.group(1).upper()}:{m.group(2) or '/'}" if m else p.strip()


def svn_date(t):
    return "{" + dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "}"


def resolve_commits(commits, edit_paths):
    """Fill in revisions the command output did not show, from the SVN log of the repositories involved.

    A revision is matched when its log time falls inside the commit command's run (tool call start to result).
    Returns a note for the digest when the lookup failed, so the handoff checks by hand instead of trusting 0.
    """
    todo = [c for c in commits if not c["rev"]]
    if not todo:
        return ""
    places = set(edit_paths)
    for c in todo:
        if c.get("cwd"):
            places.add(c["cwd"])
        places.update(bash_path(p) for p in CD_RE.findall(c["cmd"]))
    roots = {r for r in (svn_root(p) for p in places if p and os.path.exists(p)) if r}
    try:
        urls = set()
        for r in roots:
            out = subprocess.run(["svn", "info", "--show-item", "repos-root-url", str(r)],
                                 capture_output=True, timeout=60)
            u = out.stdout.decode("utf-8", errors="replace").strip()
            if u:
                urls.add(u)
        lo = min(epoch(c["start"]) for c in todo) - 2
        hi = max(epoch(c["ts"]) for c in todo) + 2
        entries = []
        for u in urls:
            out = subprocess.run(["svn", "log", "--xml", "-r", f"{svn_date(lo)}:{svn_date(hi)}", u],
                                 capture_output=True, timeout=120)
            for e in ET.fromstring(out.stdout.decode("utf-8", errors="replace")).iter("logentry"):
                entries.append((epoch(e.findtext("date") or ""), "r" + e.get("revision"), e.findtext("author") or "?"))
    except Exception as e:  # report, do not hide
        return f"리비전을 출력에서 못 찾은 커밋 {len(todo)}건의 SVN 기록 대조 실패({type(e).__name__}: {e}) → svn log 로 직접 확인"
    for c in todo:
        a, b = epoch(c["start"]) - 2, epoch(c["ts"]) + 2
        hits = sorted({f"{rev}({who})" for t, rev, who in entries if a <= t <= b})
        if hits:
            c["rev"], c["via"] = " · ".join(hits), "SVN 기록 대조"
    return ""


def svn_states(paths):
    """{path: wc-status item} for paths inside an SVN working copy; 'normal' means committed."""
    inside = [p for p in paths if svn_root(p)]
    out = {p: "normal" for p in inside}
    for i in range(0, len(inside), 40):
        batch = inside[i:i + 40]
        r = subprocess.run(["svn", "status", "--xml", "--no-ignore", *batch], capture_output=True, timeout=120)
        root = ET.fromstring(r.stdout.decode("utf-8", errors="replace"))
        norm = {os.path.normcase(os.path.abspath(p)): p for p in batch}
        for entry in root.iter("entry"):
            key = os.path.normcase(os.path.abspath(entry.get("path", "")))
            st = entry.find("wc-status")
            if key in norm and st is not None:
                out[norm[key]] = st.get("item", "?")
    return out


def svn_last_rev(path):
    r = subprocess.run(["svn", "info", "--show-item", "last-changed-revision", str(path)],
                       capture_output=True, timeout=60)
    rev = r.stdout.decode("utf-8", errors="replace").strip()
    return f"r{rev}" if rev.isdigit() else None


# ---------- digest ----------

def write_digest(sid, transcript, st, scanned, reason):
    prompts, edits, commits, _ = scanned
    tokens, model = last_context(transcript)
    window = compact_window(model) if model else None
    covered = set(st["covered"])
    open_ = [p for p in prompts if p["uuid"] not in covered]
    try:
        svn = svn_states(list(edits))
        svn_note = ""
    except Exception as e:  # report, do not hide: the handoff then has to check by hand
        svn, svn_note = {}, f"SVN 상태 확인 실패({type(e).__name__}: {e}) → 핸드오프 전에 svn status 로 직접 확인"
    commit_note = resolve_commits(commits, list(edits))

    out_dir = STATE_DIR / sid
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"digest_{now_kst():%Y%m%d-%H%M%S}.md"
    L = [f"# 압축 전 기계 요약 · {sid}", "",
         f"- 만든 시각: {now_kst():%Y-%m-%d %H:%M} KST ({reason})",
         f"- 원본 기록: `{transcript}`",
         f"- 컨텍스트: {tokens:,} 토큰" + (f" · 자동 압축 지점 {window:,}" if window else "") + f" · 모델 {model or '?'}",
         f"- 사용자 지시: 전체 {len(prompts)}건 · 이미 핸드오프에 담긴 것 {len(prompts) - len(open_)}건"
         f" · **이번에 담을 것 {len(open_)}건 ({id_range(open_)})**"]
    L += [f"- 이전 핸드오프: `{h['path']}` {h.get('rev') or ''} ({h['ts']})" for h in st["handoffs"]]
    L += ["", "## 1. 이번 핸드오프에 담을 사용자 지시 (원문 그대로)", "",
          "핸드오프에는 U 번호마다 요지와 상태(반영됨 · 남음 · 보류 · 해당 없음)를 적는다. "
          "`done` 은 U 번호가 하나라도 빠지면 통과시키지 않는다. `U3~U7` 처럼 범위로 묶어도 된다.", ""]
    for p in open_:
        who = (" · 다른 세션이 보낸 메시지" if p["text"].startswith("<cross-session-message")
               else " · 질문 창 답" if p["text"].startswith("[질문 창 답]") else "")
        if p.get("repeat_of"):
            who += f" · U{p['repeat_of']} 과 같은 글(따로 보낸 지시)"
        L += [f"### U{p['n']} · {kst(p['ts'])} KST{who}", "", fence(p["text"]), ""]
    L += ["## 2. 이 세션에서 고친 파일", ""]
    if svn_note:
        L += [f"> {svn_note}", ""]
    if edits:
        L += ["| 파일 | 도구 | 횟수 | 마지막 (KST) | SVN 상태 |", "|---|---|---|---|---|"]
        for path, e in sorted(edits.items(), key=lambda kv: epoch(kv[1]["ts"])):
            state = svn.get(path, "SVN 밖")
            state = "커밋됨" if state == "normal" else f"**{state}**" if state != "SVN 밖" else state
            L.append(f"| `{path}` | {', '.join(e['tools'])} | {e['count']} | {kst(e['ts'])} | {state} |")
    else:
        L.append("- 없음")
    L += ["", "## 3. 이 세션의 커밋", ""]
    if commit_note:
        L += [f"> {commit_note}", ""]
    L += [f"- {c['rev'] or '**리비전 못 찾음**(커밋이 실패했거나 출력이 없음 → svn log 로 확인)'}"
          + (f" ({c['via']})" if c.get("via") else "")
          + f" · {kst(c['ts'])} · `{c['cmd'].splitlines()[0][:160]}`" for c in commits] or ["- 없음"]
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out, open_, tokens


def strip_images(node):
    """Replace base64 image payloads with their size; the conversation text stays intact."""
    if isinstance(node, dict):
        # message ... source.data and toolUseResult.file.base64
        for key in ("data", "base64"):
            v = node.get(key)
            if isinstance(v, str) and len(v) > 4096 and BASE64_RE.fullmatch(v[:4096]):
                node[key] = f"[base64 {len(v):,} chars omitted by compact_handoff]"
        for v in node.values():
            strip_images(v)
    elif isinstance(node, list):
        for v in node:
            strip_images(v)


def save_segment(sid, transcript, st):
    """gzip the transcript lines added since the previous snapshot (Claude Code prunes old transcripts).

    Dropped to keep the copy small (measured 222MB -> mostly these): raw API request copies
    (api-request*, they repeat the conversation) and base64 screenshot data. The original transcript keeps both.
    """
    size = os.path.getsize(transcript)
    start = st.get("seg_offset", 0)
    if start > size:
        start = 0
    out = STATE_DIR / sid / f"transcript_{now_kst():%Y%m%d-%H%M%S}_{start}.jsonl.gz"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(transcript, "rb") as src, gzip.open(out, "wb", compresslevel=6) as dst:
        src.seek(start)
        for line in src:
            if b'"api-request' in line[:400] or b"base64" in line:
                try:
                    o = json.loads(line)
                except ValueError:
                    dst.write(line)
                    continue
                if str(o.get("type", "")).startswith("api-request"):
                    continue
                strip_images(o)
                line = json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
            dst.write(line)
    st["seg_offset"] = size
    return str(out)


def prune():
    cutoff = time.time() - KEEP_DAYS * 86400
    for f in STATE_DIR.glob("*/transcript_*.jsonl.gz"):
        if f.stat().st_mtime < cutoff:
            f.unlink()


# ---------- the request Claude sees ----------

CLOSED_STATUS_RE = re.compile(r"^status:\s*(closed|resolved|registered|superseded)\b", re.M)
RANGE_RE = re.compile(r"(?<![A-Za-z0-9])U(\d+)\s*[~\-–]\s*U?(\d+)(?!\d)")
RANGE_BACKED_RE = re.compile(r"(?<![A-Za-z0-9])r\d{3,}\b|해당 없음")


def handoff_closed(path):
    """True when the earlier handoff was closed: the file is gone (moved to _completed/ or deleted)
    or its frontmatter says closed · resolved · registered · superseded (2026-11-18: the closing
    statuses of handoff_close.py)."""
    p = Path(path)
    if not p.is_file():
        return True
    try:
        head = p.read_text(encoding="utf-8", errors="replace")[:1500]
    except OSError:
        return False
    return CLOSED_STATUS_RE.search(head) is not None


def moved_to(path):
    """Where a closed handoff went: handoff_close.py moves it to the sibling _completed/ folder."""
    p = Path(path)
    q = p.parent / "_completed" / p.name
    return q.as_posix() if q.is_file() else None


def handoff_steps(sid, existing=None):
    if existing and handoff_closed(existing):
        # added after a real incident: the request said "already exists, append to it" for a handoff this session had closed
        where = moved_to(existing)
        keep = (f"   이 세션의 이전 핸드오프 `{existing}` 는 이미 닫혔습니다"
                + (f"(`{where}` 로 옮겨짐). " if where else "(파일이 없거나 닫힘 status). ")
                + "다시 열지 말고 위 위치에 새로 씁니다.\n")
    elif existing:
        keep = f"   이 세션의 핸드오프 `{existing}` 가 이미 있으므로 새로 만들지 말고 이 문서에 덧붙입니다.\n"
    else:
        keep = "   이 세션에 이미 쓴 핸드오프가 있으면 새로 만들지 말고 그 문서를 갱신합니다.\n"
    keep += (f"   다른 세션이 쓴 인계 문서에 이어 쓸 때는 절 제목에 세션 번호 앞 8자리 `{sid[:8]}` 를 넣습니다. "
             "그러면 done 은 그 절 안의 U 번호만 셉니다(다른 세션의 U 번호와 겹치지 않게).\n")
    personal = (HOME / "personal" / "handoffs").as_posix()
    close = (f"python {HANDOFF_CLOSE} <이름> --apply 로 닫습니다. " if HANDOFF_CLOSE
             else "인계 닫기 도구를 쓰려면 COMPACT_HANDOFF_CLOSE_SCRIPT 를 지정합니다. ")
    return (
        f"1. 기계 요약: python {SCRIPT} digest --session {sid}\n"
        "   → 사용자 지시 원문(U 번호) · 고친 파일과 SVN 상태 · 커밋 리비전이 담긴 md 경로가 나옵니다. 그 파일을 읽고 씁니다.\n"
        + (f"2. 위치: 회사 프로젝트 작업이면 {TEAM_REPO}/_HANDOFF_<YYYY-MM-DD>_<주제>_next.md 에 기존 인계 양식으로 씁니다"
        "(frontmatter status: active · title: \"[인계][도메인] 주제\" — 도메인은 팀 제목 규약, 본문 첫 # 는 주제만). "
        "본문 첫 # 바로 아래에 <!-- NOW --> … <!-- /NOW --> 구역(25줄 이내)을 두고 지금 상태와 다음 한 걸음을 적습니다. 이어 쓸 때는 이 구역을 덮어쓰고 세션 절은 그 아래에 덧붙입니다(재개 도구가 이 구역을 먼저 읽습니다).\n"
        f"   회사 프로젝트가 아닌 개인 작업이면 {(HOME / 'personal' / 'handoffs').as_posix()}/ 에 쓰고 SVN 에 올리지 않습니다.\n"
           if TEAM_REPO else f"2. 위치: 개인 인계는 {personal}/ 에 쓰고 SVN 에 올리지 않습니다.\n")
        + keep +
        "3. 무손실 기준: 기계 요약 §1 의 U 번호를 하나도 빠뜨리지 않습니다. 남음 · 보류 · 진행 중인 지시는 번호마다 요지와 상태를 적습니다. "
        "이미 반영된 지시는 「U1 ~ U5 반영(r100 ~ r120)」처럼 범위와 리비전을 한 줄로 묶어도 됩니다 — "
        "범위로만 적힌 번호는 그 줄에 리비전이나 「해당 없음」이 있어야 done 을 통과합니다(인계가 기록으로 불어나지 않게, 2026-11-18). "
        "여기에 결정과 근거, 바뀐 파일과 리비전, 커밋하지 않은 변경, 다음 할 일(해결할 사람: Claude · 저자 판단 · 화면 확인 · 팀원 · 바깥), "
        "확인하지 못한 범위를 더합니다. 기계 요약 파일은 저장소 밖에 있으므로 링크로 대신하지 말고 내용을 옮깁니다.\n"
        + (f"4. 커밋: 핸드오프 파일 하나만 경로를 지정해 커밋합니다. 메시지 형식은 {COMMIT_RULES}, "
        "한글 메시지는 -F <utf8 파일> --encoding utf-8 로 넘깁니다. "
        f"이미 있는 인계에 줄만 더할 때는 python {HANDOFF_NOTE} <인계> --text-file <utf8 글> "
        "--msg \"<첫 줄>\" --msg-tail-file <꼬리 줄 파일> --done-session <세션> [--now-file <지금 상태 글>] 이 덧붙이기 · NOW 구역 덮어쓰기 · 커밋 · 5번 확인을 한 번에 합니다(heredoc 파이썬으로 짜지 않습니다). "
        "이 세션의 다른 미커밋 변경은 함께 커밋하지 말고 핸드오프에 목록으로 남깁니다.\n"
           if TEAM_REPO else "4. 개인 인계는 로컬에 보관하고 커밋하지 않은 변경을 적습니다.\n")
        + f"5. 확인: python {SCRIPT} done --session {sid} --path <핸드오프 경로>\n"
        "   → U 번호가 빠졌거나 커밋되지 않았으면 실패합니다. 통과할 때까지 고친 뒤 사용자에게 핸드오프 경로와 리비전을 한 줄로 알립니다.\n"
        "6. 닫기(이 인계의 일이 끝났을 때): 남은 일이 해결됐으면 frontmatter 에 status: resolved · resolved_by, "
        "다른 문서로 등록됐으면 status: registered · registered_in, 더 이상 쓰지 않으면 status: closed · closed_reason 을 적고 "
        + close
        + ("머리말 적기 · 커밋 · 옮기기 · 옮김 커밋을 한 번에 하려면 handoff_note.py <인계> --status resolved|registered|closed --status-note \"<근거>\" --msg \"<첫 줄>\" --msg-tail-file <꼬리 줄 파일> --close [--done-session <세션>] 을 씁니다. "
           if os.environ.get("COMPACT_HANDOFF_TEAM_REPO") else
           "남은 일은 python tools/open_items.py add <이름> \"<한 줄>\" --owner <me|ai|check> 로 대장에 넣고 registered_in 에 open_items/<이름> 을 적습니다. ")
        + "다른 인계 · 회고 · 메모리에 옮겨 적기만 한 것은 닫는 근거가 아닙니다."
    )


# ---------- hook modes ----------

def after_compact_reminder(p, sid):
    """압축 직후 「새 요청 먼저」로 미뤄 둔 인계가 응답 끝까지 없으면 Stop 을 한 번만 막고 알린다.
    True = 알렸다(이번 gate 는 여기서 끝낸다). stop_hook_active(이미 훅으로 이어진 응답)에서는 막지 않는다."""
    if (p.get("hook_event_name") or "Stop") != "Stop" or p.get("stop_hook_active"):
        return False
    st = load_state(sid)
    pend = st.get("after_compact")
    if not pend or st.get("done") or pend.get("reminded"):
        return False
    pend["reminded"] = f"{now_kst():%Y-%m-%d %H:%M}"
    save_state(st)
    last = (st.get("handoffs") or [None])[-1]
    sys.stdout.write(json.dumps({"decision": "block", "reason": (
        f"[압축 뒤 인계 미완] 압축({pend.get('ts')}) 뒤 인계에 담기지 않은 사용자 지시가 {pend.get('open')}건 있는데 "
        "인계가 아직 없습니다. 요청한 일은 끝났으니, 응답을 마치기 전에 아래 순서로 인계를 쓰고 커밋하세요(이 알림은 한 번만 뜹니다).\n"
        + handoff_steps(sid, last["path"] if last else None))}, ensure_ascii=True))
    return True


def cmd_gate(p):
    if p.get("agent_id"):
        return
    sid, tp = p.get("session_id"), p.get("transcript_path")
    if not sid or not tp or not os.path.exists(tp):
        return
    if after_compact_reminder(p, sid):
        return
    tokens, model = last_context(tp)
    if not model:
        return
    window = compact_window(model)
    if tokens < threshold(window):
        return
    st = load_state(sid)
    done = st.get("done") or {}
    ref = max(st.get("asked_at") or 0, done.get("tokens") or 0)
    if ref and tokens - ref < REASK_TOKENS:
        return
    st["asked_at"], st["transcript"] = tokens, tp
    if done:
        # a handoff already closed this cycle: ask again only for instructions that came after it
        scanned = scan(tp)
        baseline(st, scanned[0], scanned[3])
        if not [x for x in scanned[0] if x["uuid"] not in set(st["covered"])]:
            save_state(st)
            return
    save_state(st)
    last = (st.get("handoffs") or [None])[-1]
    emit(p.get("hook_event_name") or "Stop",
         f"[압축 전 핸드오프] 컨텍스트가 {tokens // 1000}k 토큰으로 자동 압축 지점 {window // 1000}k 에 가까워졌습니다. "
         "지금 하던 일을 한 단계 매듭지은 뒤, 응답을 끝내기 전에 아래 순서로 무손실 핸드오프를 쓰고 커밋하세요.\n"
         + handoff_steps(sid, last["path"] if last else None))


def cmd_snapshot(p):
    sid, tp = p.get("session_id"), p.get("transcript_path")
    if not sid or not tp or not os.path.exists(tp):
        return
    st = load_state(sid)
    st["transcript"] = tp
    scanned = scan(tp)
    baseline(st, scanned[0], scanned[3])
    digest, open_, tokens = write_digest(sid, tp, st, scanned, f"PreCompact {p.get('trigger')}")
    st["snapshots"].append({"ts": f"{now_kst():%Y-%m-%d %H:%M}", "trigger": p.get("trigger"), "tokens": tokens,
                            "digest": str(digest), "segment": save_segment(sid, tp, st),
                            "open": len(open_), "handoff_done": bool(st.get("done"))})
    st["done"] = st["asked_at"] = None
    save_state(st)
    prune()


def cmd_resume(p):
    if p.get("source") != "compact" or p.get("agent_id"):
        return
    sid, tp = p.get("session_id"), p.get("transcript_path")
    if not sid or not tp or not os.path.exists(tp):
        return
    st = load_state(sid)
    st["transcript"] = tp
    scanned = scan(tp)
    baseline(st, scanned[0], scanned[3][:-1])  # the compaction that just ran must not cover its own prompts
    open_ = [x for x in scanned[0] if x["uuid"] not in set(st["covered"])]
    st["done"] = st["asked_at"] = None
    save_state(st)
    last = (st.get("handoffs") or [None])[-1]
    snap = (st.get("snapshots") or [None])[-1]
    if not open_:
        if last:
            path = last["path"]
            where = moved_to(path) if not Path(path).is_file() else None
            if where:
                emit("SessionStart", f"[압축 후 이어 가기] 압축 전 핸드오프 {path} 는 닫혀 {where} 로 옮겨졌습니다. "
                                     "이어서 작업하기 전에 그 문서의 마지막 상태(닫힘 근거 · 이어받은 곳)를 먼저 읽으세요.")
            else:
                emit("SessionStart", f"[압축 후 이어 가기] 압축 전 핸드오프 = {path} ({last.get('rev') or 'SVN 밖'}). "
                                     "이어서 작업하기 전에 이 문서를 먼저 읽고, 이 세션 절의 남은 일과 다음 한 걸음부터 이어 갑니다.")
        return
    # 압축 뒤 인계 미완 표시 — 새 요청을 먼저 해도 응답이 끝날 때(gate · Stop) 한 번 알려 잊지 않게 한다
    st["after_compact"] = {"open": len(open_), "ts": f"{now_kst():%Y-%m-%d %H:%M}", "reminded": None}
    save_state(st)
    text = (f"[압축 후 핸드오프 보강] 방금 대화가 압축되었습니다. 핸드오프에 담기지 않은 사용자 지시가 "
            f"{len(open_)}건({id_range(open_)}) 있습니다. 사용자의 새 요청이 이 세션에 와 있으면 그 요청을 먼저 끝내고, "
            "그 응답을 마치기 전에 아래 순서로 인계를 씁니다. 새 요청이 없으면 지금 이것부터 끝냅니다"
            "(실제 사고 뒤 추가). "
            "응답을 끝낼 때 인계가 아직 없으면 한 번 더 알립니다. "
            "압축 요약만으로 판단하지 말고 기계 요약의 원문을 근거로 씁니다.\n" + handoff_steps(sid, last["path"] if last else None))
    if snap:
        text += f"\n압축 직전 기계 요약 = {snap['digest']} · 압축 직전 원본 기록 = {snap['segment']} (gzip JSONL)"
    emit("SessionStart", text)


# ---------- CLI ----------

def session_part(text, sid):
    """A handoff file can be shared with other sessions (their U numbers overlap ours).
    When a heading names this session (first 8 chars of the id), count only those sections."""
    short = sid[:8]
    lines = text.splitlines()
    heads, fence = [], False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fence = not fence
        elif not fence and (m := re.match(r"(#+)\s", line)):
            heads.append((i, len(m.group(1))))
    parts = []
    for k, (i, level) in enumerate(heads):
        if short not in lines[i]:
            continue
        end = next((j for j, lv in heads[k + 1:] if lv <= level), len(lines))
        parts.append("\n".join(lines[i:end]))
    return "\n".join(parts) if parts else None


def mentioned_ids(text):
    ids = {int(n) for n in re.findall(r"(?<![A-Za-z0-9])U(\d+)(?!\d)", text)}
    for a, b in RANGE_RE.findall(text):
        if int(a) <= int(b):
            ids.update(range(int(a), int(b) + 1))
    return ids


def unbacked_range_ids(text):
    """U numbers that appear only inside a range (`U19 ~ U34`) on lines without a revision or 「해당 없음」.

    2026-11-18 (added after a real incident): applied instructions may be
    bundled as one range line with revisions, but a bare range must not swallow instructions that are still open.
    A number written on its own anywhere (a table row, `U20 · U21`) is not counted here.
    """
    single = set()
    backed, bare = set(), set()
    for line in text.splitlines():
        spans = [(m.start(), m.end(), int(m.group(1)), int(m.group(2))) for m in RANGE_RE.finditer(line)]
        rest = line
        for s, e, _, _ in reversed(spans):
            rest = rest[:s] + " " * (e - s) + rest[e:]
        single.update(int(n) for n in re.findall(r"(?<![A-Za-z0-9])U(\d+)(?!\d)", rest))
        for _, _, a, b in spans:
            if a <= b:
                (backed if RANGE_BACKED_RE.search(line) else bare).update(range(a, b + 1))
    return bare - backed - single


def cmd_digest(a):
    st = load_state(a.session)
    tp = find_transcript(a.session, st)
    st["transcript"] = str(tp)
    scanned = scan(tp)
    baseline(st, scanned[0], scanned[3])
    out, open_, _ = write_digest(a.session, str(tp), st, scanned, "digest")
    save_state(st)
    print(out.as_posix())
    print(f"담을 사용자 지시 {len(open_)}건 ({id_range(open_)}) · 고친 파일 {len(scanned[1])}개 · 커밋 {len(scanned[2])}건")


def cmd_done(a):
    st = load_state(a.session)
    tp = find_transcript(a.session, st)
    scanned = scan(tp)
    baseline(st, scanned[0], scanned[3])
    path = Path(a.path).resolve()
    if not path.is_file():
        print(f"FAIL 핸드오프 파일이 없습니다: {path}")
        return 1
    open_ = [x for x in scanned[0] if x["uuid"] not in set(st["covered"])]
    text = path.read_text(encoding="utf-8")
    part = session_part(text, a.session)
    if part is None:
        # no heading names this session: refuse if the file names another real session,
        # because that session's U numbers would satisfy ours
        others = sorted({t for t in re.findall(r"(?<![0-9a-f])([0-9a-f]{8})(?![0-9a-f])", text)
                         if t != a.session[:8] and any((HOME / "projects").glob(f"*/{t}-*.jsonl"))})
        if others:
            print(f"FAIL 다른 세션({', '.join(others)})이 쓴 인계 문서입니다. 그 세션의 U 번호와 겹치지 않도록 "
                  f"이 세션 절의 제목에 `{a.session[:8]}` 를 넣으세요.")
            return 1
        part = text
    have = mentioned_ids(part)
    missing = [x for x in open_ if x["n"] not in have]
    if missing:
        print(f"FAIL U 번호 {len(missing)}건이 핸드오프에 없습니다: " + ", ".join(f"U{x['n']}" for x in missing))
        for x in missing[:10]:
            print(f"  U{x['n']} · {kst(x['ts'])} · {x['text'][:80]!r}")
        return 1
    bare = unbacked_range_ids(part)
    weak = [x for x in open_ if x["n"] in bare]
    if weak:
        print(f"FAIL U 번호 {len(weak)}건이 범위로만 적혀 있고, 그 줄에 리비전(r…)이나 「해당 없음」이 없습니다: "
              + ", ".join(f"U{x['n']}" for x in weak))
        print("  반영된 지시는 범위 줄에 리비전을 적고, 남음 · 보류 · 진행 중인 지시는 번호마다 요지와 상태를 따로 적습니다.")
        return 1
    rev = None
    if svn_root(path):
        item = svn_states([str(path)]).get(str(path), "?")
        if item != "normal":
            print(f"FAIL 핸드오프가 아직 커밋되지 않았습니다 (svn status = {item}): {path}")
            return 1
        rev = svn_last_rev(path)
    tokens, _ = last_context(tp)
    rec = {"path": path.as_posix(), "rev": rev, "ts": f"{now_kst():%Y-%m-%d %H:%M}", "tokens": tokens,
           "covered": len(open_)}
    st["covered"] = sorted(set(st["covered"]) | {x["uuid"] for x in open_})
    st["handoffs"].append(rec)
    st["done"] = rec
    st.pop("after_compact", None)   # 압축 뒤 인계 미완 표시를 지운다(응답 끝 알림이 더 뜨지 않게)
    save_state(st)
    print(f"OK 핸드오프 확인 · {id_range(open_)} {len(open_)}건 · {rev or 'SVN 밖(커밋 검사 생략)'} · {path.as_posix()}")
    return 0


HOOKS = {"gate": cmd_gate, "snapshot": cmd_snapshot, "resume": cmd_resume}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in HOOKS:
        sub.add_parser(name)
    d = sub.add_parser("digest")
    d.add_argument("--session", required=True)
    k = sub.add_parser("done")
    k.add_argument("--session", required=True)
    k.add_argument("--path", required=True)
    a = ap.parse_args()
    if a.cmd in HOOKS:
        try:
            HOOKS[a.cmd](read_payload())
        except Exception as e:  # never exit 2: that would block the compaction or the turn
            print(f"compact_handoff {a.cmd}: {type(e).__name__}: {e}", file=sys.stderr)
            return 1
        return 0
    sys.stdout.reconfigure(encoding="utf-8")
    return {"digest": cmd_digest, "done": cmd_done}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
