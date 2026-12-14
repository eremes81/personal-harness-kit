#!/usr/bin/env python3
"""team_line.py — SessionStart 훅: 팀 메모리(team_memory/)가 있으면 이 세션의 사람을 특정해 그 사람의 협업 스타일을 넣는다.

어디서 도나: Claude Code · OpenAI Codex · Gemini CLI · Grok Build 의 SessionStart (open_items_line.py 와 같은 규약)
무엇을 하나:
  - 팀 폴더를 찾는다(inject_memory.py · tools/frontmatter.py 와 같은 순서, SCHEMA.md §8). 없으면 아무것도 내지 않는다.
    키트 안의 예시(examples/team_memory/)는 찾지 않는다 — 선택 기능은 처음부터 꺼져 있다.
  - team_memory/users.md 「특정하는 순서」대로 사람을 정한다:
      ① 환경변수 HARNESS_TEAM_MEMBER  ② 열린 폴더 경로에 「작업 폴더 단서」가 든 줄이 딱 하나일 때.
  - 정해지면 <이름>/context.md 본문(앞 1,500자)을 넣는다. 못 정하거나 단서가 둘 이상 맞으면
    「누구의 세션인지 모른다 — 추측하지 말고 묻는다」 한 줄만 넣는다(엉뚱한 사람으로 오인하지 않게).
  - 공통 규칙(shared/)은 넣지 않는다. 필요할 때 읽고, 회고에서 합의한 뒤에만 고친다는 한 줄만 붙인다.
왜: harness-starter-kit 은 이 절차를 CLAUDE.md 지시로 두었다. 지시는 AI 가 읽고 따라야 돌지만, 훅은 세션마다 돈다.
안전: 무슨 일이 있어도 exit 0. 읽기만 한다.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

CONTEXT_CAP = 1500


def team_dir(payload: dict) -> Path | None:
    env = os.environ.get("HARNESS_TEAM_DIR")
    if env:
        d = None if env.strip().lower() == "off" else Path(env).expanduser()
        return d if d and d.is_dir() else None
    cands = [Path(os.environ[v]) / "team_memory" for v in ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR") if os.environ.get(v)]
    for key in ("cwd", "workspaceRoot"):
        if isinstance(payload.get(key), str) and payload[key].strip() not in ("", "."):
            cands.append(Path(payload[key]) / "team_memory")
    cands.append(Path.cwd() / "team_memory")
    for d in cands:
        if (d / "users.md").exists() or (d / "atoms").is_dir():
            return d
    return None


def roster(team: Path) -> list[tuple[str, str]]:
    """users.md 표의 (이름, 작업 폴더 단서). 머리줄 · 구분줄 · _ 로 시작하는 이름(공용 줄)은 뺀다."""
    p = team / "users.md"
    if not p.exists():
        return []
    rows = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(cells) < 2 or not cells[0] or set(cells[0]) <= set("-: ") or cells[0].startswith(("이름", "_")):
            continue
        rows.append((cells[0], cells[1]))
    return rows


def norm(s: str) -> str:
    return s.replace("\\", "/").lower()


def who(team: Path, payload: dict) -> tuple[str | None, str]:
    """(이름 또는 None, 근거 · 사정)."""
    env = os.environ.get("HARNESS_TEAM_MEMBER", "").strip()
    if env:
        return env, "HARNESS_TEAM_MEMBER"
    paths = [os.environ.get(v, "") for v in ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR")]
    paths += [str(payload.get(k, "")) for k in ("cwd", "workspaceRoot")] + [os.getcwd()]
    paths = [norm(p) for p in paths if p and p != "."]
    hits = sorted({name for name, clue in roster(team) if clue and any(norm(clue) in p for p in paths)})
    if len(hits) == 1:
        clue = next(c for n, c in roster(team) if n == hits[0])
        return hits[0], f"작업 폴더 단서 '{clue}'"
    if len(hits) > 1:
        return None, f"단서가 둘 이상 맞는다({' · '.join(hits)})"
    return None, "맞는 단서가 없다"


def team_atom_count(team: Path) -> int:
    try:
        return len(json.loads((team / "_jit_manifest.json").read_text(encoding="utf-8")).get("atoms", []))
    except Exception:
        return 0


def main() -> None:
    payload = {}
    try:
        if not sys.stdin.isatty():
            raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
            payload = json.loads(raw) if raw.strip() else {}
            payload = payload if isinstance(payload, dict) else {}
    except Exception:
        payload = {}
    team = team_dir(payload)
    if team is None:
        return
    event = payload.get("hook_event_name") or payload.get("hookEventName") or "SessionStart"
    rule = "공통 규칙 = team_memory/shared/(필요할 때 읽고, 회고에서 합의한 뒤에만 고친다) · 다른 팀원 폴더는 읽기만"
    name, why = who(team, payload)
    n = team_atom_count(team)
    if name is None:
        text = (f"[팀] 팀 메모리가 있다(팀 atom {n}건 주입 대상). 누구의 세션인지 모른다 — {why}. "
                f"추측하지 말고 묻는다(team_memory/users.md · HARNESS_TEAM_MEMBER). {rule}")
    else:
        ctx = team / name / "context.md"
        if ctx.exists():
            body = ctx.read_text(encoding="utf-8", errors="replace").strip()
            body = body[:CONTEXT_CAP] + ("\n[...잘림]" if len(body) > CONTEXT_CAP else "")
            text = (f"[팀] 이 세션 = {name}(근거: {why}) · 팀 atom {n}건 주입 대상 · {rule}\n\n"
                    f"=== {name} 협업 스타일 (team_memory/{name}/context.md) ===\n{body}\n=== /end ===")
        else:
            text = (f"[팀] 이 세션 = {name}(근거: {why})인데 team_memory/{name}/context.md 가 없다 — "
                    f"_template/ 을 복사해 만든다. 팀 atom {n}건 주입 대상 · {rule}")
    sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}},
                                ensure_ascii=False))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    try:
        main()
    except Exception as e:  # noqa: BLE001
        sys.stderr.write(f"[team_line] 건너뜀: {e}\n")
    sys.exit(0)
