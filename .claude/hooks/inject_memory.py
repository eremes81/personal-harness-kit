#!/usr/bin/env python3
"""UserPromptSubmit hook — 개인 PC 메모리 JIT 주입.

업무 PC 의 atom 주입 훅 패턴 차용 (2026-05-23).
개인 PC 전용 재작성 — 절대 경로·도메인 의존 제거, manifest 외부화, score 기반 우선순위.

설계 원칙:
- 항상 exit 0 (실패해도 사용자 흐름 방해 금지)
- 매칭 안 되면 빈 응답 (정상)
- score 내림차순으로 최대 3개 atom 주입
- 팀 메모리(team_memory/_jit_manifest.json, SCHEMA.md §8)가 있으면 개인 목록과 함께 읽는다. 팀 것은 [팀] 표시
- atom 본문 6000자 초과 시 truncate (잘랐다는 사실과 전체 경로를 본문 끝에 적는다)
- 한 번에 내보내는 양은 max_total_chars(기본 9000자)까지. 넘치면 고른 atom 모두에게 앞부분(overflow_head_chars, 기본 1000자)을
  먼저 주고, 남는 자리를 점수 순으로 채운다. 앞부분조차 못 싣는 atom 만 「이름 · 설명 · 경로」 한 줄로 싣는다.
  (경로만 알려 주면 AI 가 거의 읽지 않는다 — 저자 실측: 경로 안내 2,494건 가운데 따라 읽은 것 3건)
  Claude Code 는 훅 하나가 넣는 문맥이 10,000자를 넘으면 파일로 빼고 앞 2,000자만 보여 준다
  (https://code.claude.com/docs/en/hooks — Hook output). 넘기면 고른 규칙 대부분이 조용히 사라진다.
- 사람이 치지 않은 프롬프트(백그라운드 작업 알림)에는 넣지 않는다(skip_machine_prompts, 기본 켬)
- reinject_every 를 주면 같은 세션에서 이미 넣은 atom 은 그 횟수만큼의 프롬프트 동안 다시 넣지 않는다(기본 0 = 끔)

PC 분리 원칙: 본 스크립트는 개인 PC 전용. 업무 PC 경로 절대 참조 금지.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Windows 콘솔 UTF-8 강제
if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

CLAUDE_ROOT = Path(__file__).resolve().parents[1]  # ~/.claude
PROJECT_KEY = os.environ.get("CLAUDE_MEMORY_PROJECT_KEY", "<프로젝트 키>")  # ~/.claude/projects/ 아래 메모리 폴더 이름


def _memory_dir():
    """메모리 폴더 찾기 — ① 환경변수 HARNESS_MEMORY_DIR ② 이 키트 안의 memory/
    ③ 열린 폴더(CLAUDE_PROJECT_DIR · GEMINI_PROJECT_DIR · 현재 폴더)의 memory/
    ④ 전역 설치: ~/.claude/projects/<CLAUDE_MEMORY_PROJECT_KEY>/memory"""
    env = os.environ.get("HARNESS_MEMORY_DIR")
    if env:
        return Path(env).expanduser()
    # 전역 설치에서는 tools/ 와 hooks/ 가 같은 폴더 아래에 있다.
    root = Path(__file__).resolve().parents[1]
    bases = [root if root == (Path.home() / ".claude").resolve() else root.parent]
    for var in ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR"):
        if os.environ.get(var):
            bases.append(Path(os.environ[var]))
    bases.append(Path.cwd())
    for base in bases:
        if (base / "memory" / "_jit_manifest.json").exists():
            return base / "memory"
    return Path.home() / ".claude" / "projects" / PROJECT_KEY / "memory"


def _atom_path(rel):
    """manifest 의 atom 경로 풀기 — 메모리 폴더 기준 → 파일 이름만 → ~/.claude 기준(전역 설치 manifest)."""
    p = Path(rel)
    if p.is_absolute():
        return p
    mem = _memory_dir()
    for cand in (mem / p, mem / p.name, Path.home() / ".claude" / p):
        if cand.exists():
            return cand
    return mem / p


def _team_dir():
    """팀 메모리 폴더 찾기 — tools/frontmatter.py 의 team_dir() 와 같은 순서(SCHEMA.md §8).
    ① HARNESS_TEAM_DIR(off 면 끔) ② 열린 폴더(CLAUDE_PROJECT_DIR · GEMINI_PROJECT_DIR)의 team_memory/
    ③ 현재 폴더의 team_memory/. 팀 주입 목록이 있는 곳만 쓴다. 키트 안의 예시는 찾지 않는다(기본 꺼짐)."""
    env = os.environ.get("HARNESS_TEAM_DIR")
    if env:
        return None if env.strip().lower() == "off" else Path(env).expanduser()
    cands = [Path(os.environ[v]) / "team_memory" for v in ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR") if os.environ.get(v)]
    cands.append(Path.cwd() / "team_memory")
    for d in cands:
        if (d / "_jit_manifest.json").exists():
            return d
    return None


MANIFEST_PATH = _memory_dir() / "_jit_manifest.json"
LOG_PATH = CLAUDE_ROOT / "hooks" / "_injection_log.txt"
# 세션마다 「어느 atom 을 몇 번째 프롬프트에 넣었나」만 적는다(이름과 숫자뿐, 프롬프트 글은 없다). .gitignore 의 .claude/state/ 아래.
STATE_DIR = Path(os.environ.get("HARNESS_INJECT_STATE_DIR") or (CLAUDE_ROOT / "state" / "inject")).expanduser()
DEFAULT_TOTAL_CHARS = 9000      # Claude Code 의 훅 문맥 상한 10,000자보다 조금 아래
DEFAULT_HEAD_CHARS = 1000       # 자리가 모자랄 때 atom 마다 먼저 보장하는 앞부분
POINTER_RESERVE = 320           # 경로 안내 한 줄에 잡아 두는 자리
STATE_KEEP_DAYS = 14
MENU_KEY = "#menu"              # 되풀이 기록에서 규칙 차림표가 쓰는 이름(atom 이름에는 # 를 쓰지 않는다)
# 백그라운드 작업이 끝났다는 알림. Claude Code 는 이것도 UserPromptSubmit 으로 보낸다(사람이 친 글이 아니다).
MACHINE_PROMPT = re.compile(r"\A\s*(?:\[SYSTEM NOTIFICATION[^\]]*\][^<]{0,1200})?<task-notification>\s*<task-id>")


def emit_empty() -> None:
    sys.exit(0)


def safe_log(hits: list, prompt: str, meta: dict | None = None, prompt_chars: int = 0) -> None:
    """hits = 본문(전부 또는 앞부분)이 나간 atom. meta(앞부분만 나간 것 part · 경로 한 줄로 바뀐 것 ptr · 되풀이라 뺀 것 dup ·
    내보낸 글자 수 out)는 줄 끝에 붙인다.
    tools/rule_report.py 는 줄 앞부분(시각 | hits | prompt_head)만 읽으므로 예전 기록과 그대로 섞여도 된다.
    요청 글은 기본으로 적지 않는다(prompt_head 칸은 비워 둔다). config.log_prompt_chars 를 적은 만큼만 앞부분을 남긴다."""
    try:
        ts = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        head = prompt[:prompt_chars].replace("\n", " ").replace("\r", " ")
        tail = ""
        if meta:
            tail = " | meta: " + json.dumps(meta, ensure_ascii=False, separators=(",", ":"))
        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(f"{ts} | hits: {' '.join(hits)} | prompt_head: {head}{tail}\n")
    except Exception:
        pass


def _session_id(payload: dict) -> str:
    """세션을 가리는 값. 도구마다 이름이 다르고, 없는 도구도 있다(없으면 되풀이 줄이기를 하지 않는다)."""
    for key in ("session_id", "sessionId", "conversation_id", "thread_id"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return re.sub(r"[^A-Za-z0-9_.-]", "_", val.strip())[:80]
    return ""


def _state_enabled() -> bool:
    return os.environ.get("HARNESS_INJECT_STATE", "").strip().lower() != "off"


def _state_file(sid: str) -> Path:
    return STATE_DIR / f"s_{sid}.json"       # 앞에 s_ 를 붙인다 — 세션 값이 CON · NUL 같은 Windows 예약 이름이어도 파일이 된다


def _load_state(sid: str) -> dict:
    try:
        data = json.loads(_state_file(sid).read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("last"), dict) and isinstance(data.get("n"), int):
            return data
    except Exception:
        pass
    return {"n": 0, "last": {}}


def _save_state(sid: str, state: dict) -> None:
    """임시 파일에 쓰고 바꿔치기한다 — 도중에 끊겨도 반쯤 쓰인 파일이 남지 않는다. 실패해도 주입은 계속한다.
    Windows 에서는 다른 프로세스가 같은 파일을 바꾸는 순간 PermissionError 가 나므로 잠깐 쉬었다 다시 해 본다.
    끝내 못 바꾸면 임시 파일만 지운다(이번 프롬프트의 되풀이 기록 하나를 잃을 뿐이다)."""
    tmp = STATE_DIR / f"s_{sid}.{os.getpid()}.tmp"
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        target = _state_file(sid)
        is_new = not target.exists()
        tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        for attempt in range(6):
            try:
                os.replace(tmp, target)
                break
            except PermissionError:
                time.sleep(0.02 * (attempt + 1))
        if is_new:                                  # 세션의 첫 기록 때만 오래된 세션 파일을 치운다
            limit = time.time() - STATE_KEEP_DAYS * 86400
            for old in list(STATE_DIR.glob("s_*.json"))[:2000]:
                try:
                    if old.stat().st_mtime < limit and not old.is_symlink():
                        saved = json.loads(old.read_text(encoding="utf-8"))
                        if (isinstance(saved, dict) and set(saved) == {"last", "n"}
                                and isinstance(saved["last"], dict) and isinstance(saved["n"], int)):
                            old.unlink()
                except (OSError, ValueError):
                    pass
    except Exception:
        pass
    finally:
        try:
            tmp.unlink()                            # 바꿔치기에 성공했으면 이미 없다
        except OSError:
            pass


def _reset_state(sid: str) -> None:
    try:
        _state_file(sid).unlink()
    except OSError:
        pass


def _describe(atom: dict, body: str) -> str:
    """경로 안내에 쓸 한 줄 설명 — 주입 목록의 description → 머리말의 description → 첫 제목."""
    desc = atom.get("description")
    if not (isinstance(desc, str) and desc.strip()):
        m = re.search(r"^description:\s*[\"']?(.+?)[\"']?\s*$", body[:2000], re.MULTILINE)
        desc = m.group(1) if m else ""
    if not desc.strip():
        m = re.search(r"^#+\s+(.+)$", body[:4000], re.MULTILINE)
        desc = m.group(1) if m else ""
    desc = " ".join(desc.split())
    return desc[:140] + ("…" if len(desc) > 140 else "")


def rule_menu(atoms: list, path_of, limit: int) -> tuple:
    """본문이 안 나간 규칙의 「이름 — 설명 → 경로」 목록과 실은 개수. 고르는 일은 대화 중인 모델이 한다.
    설명이 없는 규칙은 고를 근거가 없어 뺀다. 규칙 파일은 열지 않는다. 한도를 넘으면 점수 낮은 쪽부터 빼고 뺀 수를 적는다."""
    head = ("\n\n=== [JIT] 규칙 차림표 — 위에 본문이 없는 규칙의 이름 · 설명 · 경로 ===\n"
            "이번 요청이나 뒤이은 요청이 어느 설명에 해당하면, 답하기 전에 그 파일을 먼저 읽고 따르세요. "
            "낱말만 겹치고 하려는 일이 다르면 읽지 마세요. 해당하는 것이 없으면 이 목록은 언급하지 마세요.\n")
    tail = "=== /end ===\n"
    rows = []
    for atom in atoms:
        desc = atom.get("description")
        if isinstance(desc, str) and desc.strip():
            desc = " ".join(desc.split())
            tag = "[팀] " if atom.get("_scope") == "team" else ""
            rows.append(f"- {tag}{atom['name']} — {desc[:200]}{'…' if len(desc) > 200 else ''} → {path_of(atom)}\n")
    kept = len(rows)
    while kept:
        more = f"(자리가 모자라 {len(rows) - kept}개는 뺐습니다)\n" if kept < len(rows) else ""
        text = head + "".join(rows[:kept]) + more + tail
        if len(text) <= limit:
            return text, kept
        kept -= 1
    return "", 0


def nested_repeat(pattern):
    """무제한 반복 안의 무제한 반복은 실패 시 탐색 시간이 폭증할 수 있다."""
    # 독립 실행하는 훅과 점검기에 같은 검사를 둔다.
    stack = [False]
    for token in re.findall(r"\\.|\[(?:\\.|[^\]\\])*\]|\)(?:[+*]|\{\d*,\})|[()+*]|\{\d*,\}", pattern):
        if token == "(":
            stack.append(False)
        elif token.startswith(")") and len(stack) > 1:
            inner = stack.pop()
            repeated = len(token) > 1
            if inner and repeated:
                return True
            stack[-1] |= inner or repeated
        elif token[0] in "+*{":
            stack[-1] = True
    return False


def atom_matches(atom: dict, prompt: str) -> bool:
    """Legacy regex on full prompt, or opt-in subject + intent - exclusion in one scope."""
    rx = atom["regex"]
    fields = ("intent_regex", "exclude_regex")
    if any(nested_repeat(atom[k]) for k in ("regex", *fields) if k in atom):
        return False
    if not any(k in atom for k in fields):
        return bool(re.search(rx, prompt, re.IGNORECASE))

    # Split explicit punctuation only; this is not natural-language scope resolution.
    # Invalid optional configuration disables this atom, not unrelated atoms.
    patterns = {}
    for k in fields:
        if k in atom:
            value = atom[k]
            if not isinstance(value, str) or not value.strip():
                return False
            patterns[k] = re.compile(value, re.IGNORECASE)
    subject = re.compile(rx, re.IGNORECASE)
    intent, exclude = patterns.get("intent_regex"), patterns.get("exclude_regex")
    for scope in re.split(r"[!?。！？;；\r\n]+|\.(?=\s|$)", prompt):
        if subject.search(scope) and (intent is None or intent.search(scope)):
            if exclude is None or not exclude.search(scope):
                return True
    return False


def main() -> None:
    try:
        # Windows stdin UTF-8 강제 (한글 prompt 처리)
        if hasattr(sys.stdin, "buffer"):
            raw_bytes = sys.stdin.buffer.read()
            raw = raw_bytes.decode("utf-8", errors="replace")
        else:
            raw = sys.stdin.read()
        if not raw.strip():
            emit_empty()
            return
        payload = json.loads(raw)
    except Exception:
        emit_empty()
        return

    # 대화가 압축되거나 비워지면 앞서 넣은 atom 도 문맥에서 사라진다. 그때는 되풀이 기록을 지워 다시 넣게 한다.
    # (.claude/settings.json 의 SessionStart "compact|clear" 에 이 훅을 한 번 더 걸어 둔다)
    if isinstance(payload, dict) and (payload.get("hook_event_name") or payload.get("hookEventName")) == "SessionStart":
        sid = _session_id(payload)
        if sid and payload.get("source") in ("compact", "clear"):
            _reset_state(sid)
        emit_empty()
        return

    prompt = ""
    if isinstance(payload, dict):
        # 도구마다 키 이름이 조금씩 다르다(Claude Code · Codex · Gemini CLI · Grok Build).
        for key in ("prompt", "user_prompt", "userPrompt", "message"):
            val = payload.get(key)
            if isinstance(val, str) and val.strip():
                prompt = val
                break
    # 들어온 이벤트 이름을 그대로 돌려준다(Gemini CLI 는 BeforeAgent, 나머지는 UserPromptSubmit).
    event_name = ((payload.get("hook_event_name") or payload.get("hookEventName")) if isinstance(payload, dict) else None) or "UserPromptSubmit"
    if not prompt:
        emit_empty()
        return

    # 개인 주입 목록 + (있으면) 팀 주입 목록. 둘 중 하나만 있어도 돈다. config 는 개인 목록 것을 먼저 쓴다.
    atoms, cfg, loaded, unreadable = [], None, 0, []
    team = _team_dir()
    for scope, path, base in (("personal", MANIFEST_PATH, None),
                              ("team", team / "_jit_manifest.json" if team else None, team)):
        if path is None:
            continue
        try:
            manifest = json.loads(path.read_text(encoding="utf-8-sig"))   # 메모장이 붙이는 BOM 이 있어도 읽는다
            if not isinstance(manifest, dict) or not isinstance(manifest.get("atoms", []), list):
                raise ValueError("atoms 목록이 없음")
        except FileNotFoundError:
            continue
        except Exception as e:                       # 파일은 있는데 못 읽는다(다른 인코딩 · 깨진 JSON)
            unreadable.append(f"- {path} ({type(e).__name__})")
            continue
        loaded += 1
        for a in manifest.get("atoms", []):
            # 꼴이 틀린 항목은 그 항목만 뺀다. 하나 때문에 나머지 규칙까지 멈추지 않게 한다(tools/jit_check.py 가 알려 준다).
            if isinstance(a, dict) and all(isinstance(a.get(k), str) and a.get(k) for k in ("name", "path", "regex")):
                atoms.append({**a, "_scope": scope, "_base": base})
        if cfg is None and isinstance(manifest.get("config"), dict):
            cfg = manifest["config"]
    if not loaded:
        if unreadable and not MACHINE_PROMPT.match(prompt):
            # 규칙이 하나도 안 들어가는데 아무도 모르는 상태를 만들지 않는다.
            warn = ("\n\n=== [JIT] ⚠ 주입 목록을 읽지 못해 규칙을 하나도 넣지 못했습니다 ===\n" + "\n".join(unreadable)
                    + "\n사용자에게 이 사실을 한 줄로 알리고 python tools/jit_check.py 로 확인하도록 안내하세요."
                    " (저장 형식은 UTF-8 JSON)\n=== /end ===\n")
            sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": event_name, "additionalContext": warn}},
                                        ensure_ascii=False))
        emit_empty()
        return
    cfg = cfg or {}

    def cfg_int(key: str, default: int, minimum: int = 0) -> int:
        """숫자가 아니거나 너무 작으면 기본값을 쓴다("3" 처럼 따옴표로 적은 숫자는 받아 준다)."""
        try:
            value = int(cfg.get(key, default))
        except (TypeError, ValueError):
            return default
        return value if value >= minimum else default

    max_matches = cfg_int("max_matches", 3, 1)
    max_body = cfg_int("max_atom_body", 6000, 1)
    log_enabled = cfg.get("log_enabled", True)
    default_role = cfg.get("default_role", "worker")

    max_total = cfg_int("max_total_chars", DEFAULT_TOTAL_CHARS)     # 0 = 합계 상한 없음(예전 동작)
    reinject_every = cfg_int("reinject_every", 0)                   # 0 = 프롬프트마다 넣는다(예전 동작)
    head_chars = cfg_int("overflow_head_chars", DEFAULT_HEAD_CHARS)   # 0 = 자리가 모자라면 통째로 싣거나 경로 한 줄만

    menu_chars = cfg_int("rule_menu_chars", 0)                      # 0 = 규칙 차림표를 내지 않는다(예전 동작)

    if cfg.get("skip_machine_prompts", True) and MACHINE_PROMPT.match(prompt):
        emit_empty()
        return

    # ── 역할 인식 (관리자/작업자 가중치 차등) ──
    # 이 hook은 Claude Code 세션에서 돈다 → 기본 역할 = worker(작업자).
    # 환경변수 MEMORY_INJECT_ROLE로 재정의 가능(orchestrator|worker).
    # Hermes(관리자)가 같은 manifest를 읽을 땐 orchestrator로 호출하면 됨.
    role = os.environ.get("MEMORY_INJECT_ROLE", default_role).strip().lower()
    if role not in ("orchestrator", "worker"):
        role = "worker"

    def role_score(atom: dict) -> float:
        # scores{orchestrator,worker} 있으면 역할값, 없으면 단일 score 폴백(하위호환).
        scores = atom.get("scores")
        value = scores.get(role, 0) if isinstance(scores, dict) and role in scores else atom.get("score", 0)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return value                             # 적힌 그대로 돌려준다(머리줄의 score 표기가 달라지지 않게)
        try:
            return float(value)                      # "70" 처럼 따옴표로 적은 숫자
        except (TypeError, ValueError):
            return 0                                 # 숫자가 아닌 점수는 0 으로 본다(그 atom 만 빠진다)

    # 역할 점수 내림차순 정렬 후 매칭
    atoms_sorted = sorted(atoms, key=role_score, reverse=True)

    def atom_key(atom: dict) -> str:
        return ("team:" if atom.get("_scope") == "team" else "") + str(atom.get("name"))

    sid = _session_id(payload) if (reinject_every and _state_enabled()) else ""
    state = _load_state(sid) if sid else None
    turn = 0
    if state is not None:
        state["n"] += 1
        turn = state["n"]

    matches, repeats = [], []
    for atom in atoms_sorted:
        if len(matches) >= max_matches:
            break
        # 역할 점수 0 이하면 그 역할에 무의미한 atom → 주입 제외
        if role_score(atom) <= 0:
            continue
        try:
            if not atom_matches(atom, prompt):
                continue
        except (re.error, TypeError, KeyError):
            continue
        # 이 세션에서 최근에 이미 넣은 atom 은 건너뛴다. 자리를 차지하지 않으므로 그 아래 점수의 atom 이 대신 들어온다.
        last = state["last"].get(atom_key(atom)) if state is not None else None
        if isinstance(last, int) and turn - last < reinject_every:
            repeats.append(atom_key(atom))
            continue
        matches.append(atom)

    def path_of(atom: dict) -> Path:
        return (atom["_base"] / atom["path"]) if atom.get("_scope") == "team" else _atom_path(atom["path"])

    # 차림표를 낼 차례인가 — 본문과 같은 간격(reinject_every)으로 되풀이를 줄인다. 압축되면 기록이 지워져 다시 나간다.
    menu_last = state["last"].get(MENU_KEY) if state is not None else None
    menu_due = menu_chars > 0 and not (isinstance(menu_last, int) and turn - menu_last < reinject_every)

    if not matches and not menu_due:
        if state is not None:
            _save_state(sid, state)
        emit_empty()
        return

    # 고른 atom 을 점수 순으로 읽는다. allowed = 이 atom 에서 실을 수 있는 가장 긴 길이(본문 상한 max_atom_body 까지).
    items = []
    for atom in matches:
        team_atom = atom.get("_scope") == "team"
        atom_path = path_of(atom)
        try:
            body = atom_path.read_text(encoding="utf-8-sig")
        except Exception:
            continue
        if not body.strip():
            continue                                   # 빈 파일은 실을 것이 없다
        tag = "[팀] " if team_atom else ""
        pointer = f"- {tag}{atom['name']} — {_describe(atom, body)} (본문 {len(body)}자) → {atom_path}"
        items.append({"key": atom_key(atom), "name": atom["name"], "tag": tag, "score": role_score(atom), "path": atom_path,
                      "body": body, "full": len(body), "allowed": min(len(body), max_body),
                      "pointer": pointer[:POINTER_RESERVE - 1]})

    if not items and not menu_due:
        emit_empty()
        return

    def render(it: dict, take: int) -> str:
        body = it["body"][:take]
        if take < it["full"]:
            body += ("\n\n[...truncated]\n"
                     f"(전체 {it['full']}자 가운데 앞 {take}자만 실었습니다. 나머지가 필요하면 이 파일을 읽으세요: {it['path']})\n")
        return (f"\n\n=== [JIT Inject] {it['tag']}{it['name']} (role {role}, score {it['score']}) ===\n\n"
                f"{body}\n\n=== /end {it['name']} ===\n")

    POINTER_HEAD = (f"\n\n=== [JIT] 한 번에 실을 수 있는 양({max_total}자)을 넘어 본문을 싣지 못한 규칙 — "
                    "이 작업에 필요하면 아래 경로의 파일을 읽으세요 ===\n")
    POINTER_TAIL = "\n=== /end ===\n"

    def pointer_section(indexes: list) -> str:
        return (POINTER_HEAD + "\n".join(items[i]["pointer"] for i in indexes) + POINTER_TAIL) if indexes else ""

    def assemble(takes: list) -> str:
        """takes[i] = 그 atom 에서 실을 글자 수. 0 이면 경로 한 줄, None 이면 아무것도 싣지 않는다."""
        return ("".join(render(it, t) for it, t in zip(items, takes) if t)
                + pointer_section([i for i, t in enumerate(takes) if t == 0]))

    takes = [it["allowed"] for it in items]
    if max_total and len(assemble(takes)) > max_total:
        # 자리가 모자란다. ① 모두에게 앞부분만 ② 그것도 안 들어가면 점수 낮은 것부터 경로 한 줄로(그마저 안 되면 뺀다)
        # ③ 남는 자리를 점수 순으로 채운다. 앞부분 보장을 끈 경우(head_chars = 0)에는 통째로 들어갈 때만 본문을 싣는다.
        takes = [min(it["allowed"], head_chars) for it in items]
        fixed = set()                                   # 경로 한 줄로 내려간 것 — ③에서 다시 올리지 않는다
        while len(assemble(takes)) > max_total:
            bodies = [i for i, t in enumerate(takes) if t]
            lines = [i for i, t in enumerate(takes) if t == 0]
            if head_chars and bodies:
                takes[bodies[-1]] = 0
                fixed.add(bodies[-1])
            elif lines:
                takes[lines[-1]] = None
            else:
                break
        for i, it in enumerate(items):
            if takes[i] is None or i in fixed or takes[i] >= it["allowed"]:
                continue
            before = takes[i]
            takes[i] = it["allowed"]
            over = len(assemble(takes)) - max_total
            if over > 0:
                takes[i] = max(before, it["allowed"] - over) if head_chars else before
                while takes[i] > before and len(assemble(takes)) > max_total:    # 잘림 안내가 붙으며 늘어난 만큼 더 줄인다
                    takes[i] = max(before, takes[i] - (len(assemble(takes)) - max_total))

    context = assemble(takes)
    hits = [it["key"] for it, t in zip(items, takes) if t]                       # 본문(전부 또는 앞부분)이 나간 것
    partial = [it["key"] for it, t in zip(items, takes) if t and t < it["allowed"]]
    shown_pointers = [it["key"] for it, t in zip(items, takes) if t == 0]
    dropped = [it["key"] for it, t in zip(items, takes) if t is None]
    if state is not None:
        # 실을 수 있는 만큼 다 실은 atom 만 「넣었다」로 적는다. 앞부분이나 경로 한 줄만 나간 atom 은 다음에 걸릴 때
        # 자리를 다시 얻는다(그때는 먼저 들어간 atom 들이 되풀이로 빠져 자리가 난다).
        for it, t in zip(items, takes):
            if t and t >= it["allowed"]:
                state["last"][it["key"]] = turn

    menu_count = 0
    if menu_due:
        # 본문이 먼저다. 차림표는 합계 상한에서 남은 자리만 쓴다.
        room = min(menu_chars, max_total - len(context)) if max_total else menu_chars
        seen = set(hits) | set(shown_pointers) | set(repeats)
        rest = [a for a in atoms_sorted if role_score(a) > 0 and atom_key(a) not in seen]
        menu, menu_count = rule_menu(rest, path_of, room)
        context += menu
        if menu and state is not None:
            state["last"][MENU_KEY] = turn
    if state is not None:
        _save_state(sid, state)

    if not context:
        emit_empty()
        return

    # 자체검사가 부른 주입은 기록하지 않는다 — tools/rule_report.py 의 횟수에 시험이 섞이지 않게.
    # 차림표만 나간 요청도 적지 않는다 — 들어간 규칙이 없어서 요청 수만 부풀린다.
    if hits and log_enabled and os.environ.get("HARNESS_INJECTION_LOG", "").strip().lower() != "off":
        meta = {"out": len(context)}
        if sid:
            meta["sid"] = sid[:8]
        if partial:
            meta["part"] = partial
        if shown_pointers:
            meta["ptr"] = shown_pointers
        if dropped:
            meta["drop"] = dropped
        if repeats:
            meta["dup"] = repeats
        if menu_count:
            meta["menu"] = menu_count
        safe_log(hits, prompt, meta, cfg_int("log_prompt_chars", 0))   # 0 = 요청 글을 남기지 않는다

    output = {
        "hookSpecificOutput": {
            "hookEventName": event_name,
            "additionalContext": context,
        }
    }
    sys.stdout.write(json.dumps(output, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        emit_empty()
