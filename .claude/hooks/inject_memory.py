#!/usr/bin/env python3
"""UserPromptSubmit hook — 개인 PC 메모리 JIT 주입.

업무 PC 의 atom 주입 훅 패턴 차용 (2026-05-23).
개인 PC 전용 재작성 — 절대 경로·도메인 의존 제거, manifest 외부화, score 기반 우선순위.

설계 원칙:
- 항상 exit 0 (실패해도 사용자 흐름 방해 금지)
- 매칭 안 되면 빈 응답 (정상)
- score 내림차순으로 최대 3개 atom 주입
- 팀 메모리(team_memory/_jit_manifest.json, SCHEMA.md §8)가 있으면 개인 목록과 함께 읽는다. 팀 것은 [팀] 표시
- atom 본문 6000자 초과 시 truncate

PC 분리 원칙: 본 스크립트는 개인 PC 전용. 업무 PC 경로 절대 참조 금지.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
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
    bases = [Path(__file__).resolve().parents[2]]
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


def emit_empty() -> None:
    sys.exit(0)


def safe_log(hits: list, prompt: str) -> None:
    try:
        ts = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        head = prompt[:80].replace("\n", " ")
        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(f"{ts} | hits: {' '.join(hits)} | prompt_head: {head}\n")
    except Exception:
        pass


def atom_matches(atom: dict, prompt: str) -> bool:
    """Legacy regex on full prompt, or opt-in subject + intent - exclusion in one scope."""
    rx = atom["regex"]
    fields = ("intent_regex", "exclude_regex")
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
    for scope in re.split(r"[.!?。！？;；\r\n]+", prompt):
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
    atoms, cfg, loaded = [], None, 0
    team = _team_dir()
    for scope, path, base in (("personal", MANIFEST_PATH, None),
                              ("team", team / "_jit_manifest.json" if team else None, team)):
        if path is None:
            continue
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        loaded += 1
        for a in manifest.get("atoms", []):
            if isinstance(a, dict):
                atoms.append({**a, "_scope": scope, "_base": base})
        if cfg is None:
            cfg = manifest.get("config", {})
    if not loaded:
        emit_empty()
        return
    cfg = cfg or {}
    max_matches = cfg.get("max_matches", 3)
    max_body = cfg.get("max_atom_body", 6000)
    log_enabled = cfg.get("log_enabled", True)
    default_role = cfg.get("default_role", "worker")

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
        if isinstance(scores, dict) and role in scores:
            return scores.get(role, 0)
        return atom.get("score", 0)

    # 역할 점수 내림차순 정렬 후 매칭
    atoms_sorted = sorted(atoms, key=role_score, reverse=True)

    matches = []
    for atom in atoms_sorted:
        if len(matches) >= max_matches:
            break
        # 역할 점수 0 이하면 그 역할에 무의미한 atom → 주입 제외
        if role_score(atom) <= 0:
            continue
        try:
            if atom_matches(atom, prompt):
                matches.append(atom)
        except (re.error, TypeError, KeyError):
            continue

    if not matches:
        emit_empty()
        return

    chunks = []
    hits = []
    for atom in matches:
        team_atom = atom.get("_scope") == "team"
        atom_path = (atom["_base"] / atom["path"]) if team_atom else _atom_path(atom["path"])
        try:
            body = atom_path.read_text(encoding="utf-8")
        except Exception:
            continue
        if len(body) > max_body:
            body = body[:max_body] + "\n\n[...truncated]\n"
        name = atom["name"]
        score = role_score(atom)
        tag = "[팀] " if team_atom else ""
        chunks.append(
            f"\n\n=== [JIT Inject] {tag}{name} (role {role}, score {score}) ===\n\n"
            f"{body}\n\n=== /end {name} ===\n"
        )
        hits.append(f"team:{name}" if team_atom else name)

    if not chunks:
        emit_empty()
        return

    # 자체검사가 부른 주입은 기록하지 않는다 — tools/rule_report.py 의 횟수에 시험이 섞이지 않게.
    if log_enabled and os.environ.get("HARNESS_INJECTION_LOG", "").strip().lower() != "off":
        safe_log(hits, prompt)

    output = {
        "hookSpecificOutput": {
            "hookEventName": event_name,
            "additionalContext": "".join(chunks),
        }
    }
    sys.stdout.write(json.dumps(output, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        emit_empty()
