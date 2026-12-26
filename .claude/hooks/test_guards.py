#!/usr/bin/env python3
"""test_guards.py — 안전 훅 · 남은 일 훅 자체 시험 (kit_selfcheck 18번이 부른다).

임시 git 저장소 · 임시 메모리 폴더를 만들어, 걸려야 하는 입력과 걸리면 안 되는 입력을 함께 넣는다.
  revert_guard     : 수정 있는 restore · checkout -- · reset --hard · clean -f · 변수 대상 → ask, 무인 → deny,
                     수정 없음 · --staged · 가지 전환 · 커밋 메시지 속 글자 · heredoc 본문 · 끔 · 빈 입력 · 깨진 JSON → 조용
  open_items_line  : 빈 대장 → 조용, 열린 항목 → 한 줄, 닫은 항목은 세지 않음
출력 마지막 줄 = "selftest PASS []" 또는 "selftest FAIL [실패 목록]".  git 이 없으면 git 시험은 건너뛴다고 적는다.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
fails: list[str] = []


def run(hook: str, payload, env: dict | None = None) -> str:
    data = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    e = {k: v for k, v in os.environ.items() if not k.startswith("HARNESS_")}
    e.update(env or {})
    p = subprocess.run([sys.executable, str(HOOKS / f"{hook}.py")], input=data.encode("utf-8"),
                       capture_output=True, env=e, timeout=60)
    if p.returncode != 0:
        fails.append(f"{hook}: rc={p.returncode}")
    return p.stdout.decode("utf-8", errors="replace").strip()


def decision(out: str) -> str:
    if not out:
        return "none"
    try:
        d = json.loads(out)
    except json.JSONDecodeError:
        return "bad-json"
    return d.get("hookSpecificOutput", {}).get("permissionDecision") or d.get("decision") or "other"


def expect(label: str, got: str, want: str) -> None:
    if got != want:
        fails.append(f"{label}: {got} ≠ {want}")


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True)


def test_git_guards(t: Path) -> None:
    if shutil.which("git") is None:
        print("git 없음 — revert_guard 시험 건너뜀")
        return
    repo = t / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "t")
    git(repo, "config", "core.autocrlf", "false")
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    (repo / "b.txt").write_text("b\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "init")
    (repo / "a.txt").write_text("a changed\n", encoding="utf-8")
    (repo / "new.txt").write_text("new\n", encoding="utf-8")

    (repo / "sub").mkdir()

    def p(cmd: str) -> dict:
        return {"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": str(repo)}

    for cmd, want in [
        ("git restore a.txt", "ask"), ("git restore b.txt", "none"), ("git restore --staged a.txt", "none"),
        ("git checkout -- .", "ask"), ("git checkout HEAD a.txt", "ask"), ("git checkout -b feature", "none"),
        ("git reset --hard", "ask"), ("git clean -fd", "ask"), ("git clean -n", "none"),
        ('git commit -m "git restore a.txt 를 설명"', "none"), ("cat > x.md <<'EOF'\ngit reset --hard\nEOF", "none"),
        ("git clean -fd 2>&1", "ask"), ("(cd sub && git reset --hard)", "ask"),
        ("timeout 30 git reset --hard", "ask"), ('bash -c "git checkout -- ."', "ask"),
        ("git clean -nfd 2>&1", "none"), ("(cd sub && git status) && git restore b.txt", "none"),
        ("timeout 30 git reset --soft", "none"), ('bash -c "git checkout -- b.txt"', "none"),
        ('echo "bash -c git reset --hard"', "none"), ("git commit -m '(git reset --hard)'", "none"),
        ("git restore $FILE", "ask"), ("cd sub && git status", "none"), ("echo hi", "none"),
    ]:
        expect(f"revert_guard `{cmd.splitlines()[0]}`", decision(run("revert_guard", p(cmd))), want)
    expect("revert_guard 무인", decision(run("revert_guard", p("git restore a.txt"), {"HARNESS_UNATTENDED": "1"})), "deny")
    expect("revert_guard 끔", decision(run("revert_guard", p("git restore a.txt"), {"HARNESS_GUARD_ASK_OFF": "revert_guard"})), "none")
    expect("revert_guard 빈 입력", decision(run("revert_guard", "")), "none")
    expect("revert_guard 깨진 JSON", decision(run("revert_guard", "{bad")), "none")


def test_open_items(t: Path) -> None:
    mem = t / "memory"
    (mem / "open_items").mkdir(parents=True)
    env = {"HARNESS_MEMORY_DIR": str(mem)}
    expect("open_items_line 빈 대장", decision(run("open_items_line", "{}", env)), "none")
    (mem / "open_items" / "do-this.md").write_text(
        '---\nname: do-this\ntitle: "할 일"\nowner: ai\nstatus: open\ncreated: 2026-01-05\n---\n', encoding="utf-8")
    (mem / "open_items" / "done-that.md").write_text(
        '---\nname: done-that\ntitle: "끝난 일"\nowner: me\nstatus: done\ncreated: 2026-01-01\nresolved_by: "커밋"\n---\n',
        encoding="utf-8")
    out = run("open_items_line", "{}", env)
    ctx = json.loads(out).get("hookSpecificOutput", {}).get("additionalContext", "") if out else ""
    if "열린 1" not in ctx or "do-this" not in ctx or "done-that" in ctx:
        fails.append(f"open_items_line 한 줄: {ctx[:120]!r}")


def main() -> int:
    with tempfile.TemporaryDirectory() as d:
        t = Path(d)
        test_git_guards(t)
        test_open_items(t)
    print(f"selftest {'PASS' if not fails else 'FAIL'} {fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main())
