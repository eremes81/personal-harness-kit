#!/usr/bin/env python3
# ============================================================================
#  kit_selfcheck.py  —  키트가 네 도구(Claude Code · Codex · Gemini CLI · Grok Build)에서
#                       도는지 한 번에 검사한다.  실행: python tools/kit_selfcheck.py
# ----------------------------------------------------------------------------
#  1 문법 · 2 설정 3종(+전역 예시) · 3 훅 E2E(도구별 stdin 4종) · 4 SessionStart 훅
#  5 압축 인계 훅(다른 도구 입력에 조용히 끝나는지) · 6 지침 사본 · 7 공개 게이트(+자기 시험)
#  8 머리말 검사(+자기 시험) · 9 주입 목록 = atom 머리말 · 10 주입 점검(+자기 시험) · 11 점수 리포트 · 12 회고 스킬
#  13 상태 표시줄 · 14 압축 인계 자체 시험 · 15 회고 수신함 → 세션 요약 · 16 명령 · 17 규칙 수명주기
#  18 안전 훅 · 남은 일 훅 자체 시험 · 19 문서 레이어(검사 + 자기 시험 · 목차 · 새 문서 · 올리기 · 내리기) · 20 남은 일 대장
#  21 팀 메모리(기본 꺼짐 · 켠 뒤 주입 · 세션 시작 줄 · new_atom --team · 점검기 자기 시험 · 예시 폴더 점검)
#  22 규칙 보고(실제 훅 기록 → 횟수 · 0회 · 다시 볼 때 · 충돌 후보, 빼야 하는 것 · 머리말 날짜 검사)
#  훅은 임시 홈 폴더에서 돌린다 — 이 PC 의 ~/.claude 를 건드리지 않는다.
#  의존성: 파이썬 표준 라이브러리만.
# ============================================================================
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / ".claude" / "hooks"
SAMPLE_PROMPT = "사이드 프로젝트 일정 공유 도구 진행 상황 정리해 줘"
EXPECT_ATOM = "project_sample"          # 위 문장에 딸려 나와야 하는 예시 메모리

# 도구별 stdin 모양(공식 문서 기준). 이벤트 이름이 다른 건 Gemini 뿐.
CONTRACTS = {
    "Claude Code": {"hook_event_name": "UserPromptSubmit", "prompt": SAMPLE_PROMPT, "cwd": "."},
    "OpenAI Codex": {"hook_event_name": "UserPromptSubmit", "prompt": SAMPLE_PROMPT, "turn_id": "t1"},
    "Gemini CLI": {"hook_event_name": "BeforeAgent", "prompt": SAMPLE_PROMPT, "session_id": "s1"},
    "Grok Build": {"hookEventName": "UserPromptSubmit", "prompt": SAMPLE_PROMPT, "workspaceRoot": "."},
}
CONFIGS = {
    ".claude/settings.json": ["hooks", "UserPromptSubmit"],
    ".codex/hooks.json": ["hooks", "UserPromptSubmit"],
    ".gemini/settings.json": ["hooks", "BeforeAgent"],
    "global-settings.example.json": ["hooks", "UserPromptSubmit"],
}
GATE = [
    ("이메일 주소", re.compile(r"[A-Za-z0-9._%+-]+@(?!example\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("휴대전화 번호", re.compile(r"\b01[016789]-?\d{3,4}-?\d{4}\b")),
    ("개인 홈 경로", re.compile(r"(?:[A-Za-z]:\\Users\\[^\\\s]+|/Users/[^/\s]+|/home/[^/\s]+)")),
    ("토큰", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}")),
]
results: list[tuple[str, str, str]] = []


def mark(state, item, note=""):
    results.append((state, item, note))


def env_for(home: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HARNESS_", "HUB_", "CLAUDE_", "GEMINI_", "MEMORY_INJECT", "PYTHONUTF8", "PYTHONIOENCODING"))}
    env["USERPROFILE"] = env["HOME"] = str(home)       # Path.home() 이 임시 폴더를 보게
    env["HARNESS_INJECTION_LOG"] = "off"               # 시험 주입이 사용자의 주입 기록에 섞이지 않게
    env["HARNESS_INJECT_STATE"] = "off"                # 같은 입력을 되풀이해 넣으므로 「이미 넣은 atom 건너뛰기」는 끈다
    return env


def run(script: str, payload, home: Path, *args):
    data = payload if isinstance(payload, (bytes, str)) else json.dumps(payload, ensure_ascii=False)
    if isinstance(data, str):
        data = data.encode("utf-8")
    env = env_for(home)
    if script == "inject_memory":
        env.update(HARNESS_MEMORY_DIR=str(sample_memory(home)), HARNESS_TEAM_DIR="off")
    if script == "hub_git_sync":
        env["HUB_REPO"] = str(home)
    p = subprocess.run([sys.executable, str(HOOKS / f"{script}.py"), *args], input=data,
                       capture_output=True, env=env, cwd=str(ROOT), timeout=60)
    out = p.stdout.decode("utf-8", errors="replace").strip()
    return p.returncode, out, p.stderr.decode("utf-8", errors="replace")


def parse(out: str):
    if not out:
        return None, "출력 없음"
    try:
        return json.loads(out), ""
    except Exception as e:  # noqa: BLE001
        return None, f"JSON 아님: {e}: {out[:80]!r}"


def check_compile():
    bad = []
    files = [p for p in ROOT.rglob("*.py") if ".git" not in p.parts]
    for p in files:
        try:
            compile(p.read_text(encoding="utf-8"), str(p), "exec")
        except SyntaxError as e:
            bad.append(f"{p.relative_to(ROOT)}: {e}")
    mark("FAIL" if bad else "OK", "1 문법", "; ".join(bad) or f"{len(files)}개 파일")


def check_configs():
    for name, path in CONFIGS.items():
        f = ROOT / name
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            mark("FAIL", f"2 설정 {name}", f"읽기·JSON 오류: {e}")
            continue
        node = data
        for key in path:
            node = node.get(key) if isinstance(node, dict) else None
        if not node:
            mark("FAIL", f"2 설정 {name}", f"{'.'.join(path)} 없음")
            continue
        missing = set()
        for entries in data["hooks"].values():
            for entry in entries:
                for h in entry.get("hooks", []):
                    for key in ("command", "commandWindows"):
                        for tok in re.findall(r"hooks/(\w+)\.py", h.get(key, "")):
                            if not (HOOKS / f"{tok}.py").exists():
                                missing.add(tok)
        mark("FAIL" if missing else "OK", f"2 설정 {name}", f"없는 훅: {sorted(missing)}" if missing else "JSON · 훅 파일 OK")


def sample_memory(home: Path) -> Path:
    """주입 동작 시험용 메모리. 사용자가 키트의 예시 atom 을 바꿔도 같은 입력으로 검사한다."""
    mem = home / "sample_memory"
    mem.mkdir(exist_ok=True)
    atom = {"name": EXPECT_ATOM, "path": EXPECT_ATOM + ".md", "regex": "일정 공유", "score": 70}
    (mem / atom["path"]).write_text("일정 공유 시험", encoding="utf-8")
    (mem / "_jit_manifest.json").write_text(json.dumps({"atoms": [atom]}), encoding="utf-8")
    return mem


def check_inject(home: Path):
    for agent, payload in CONTRACTS.items():
        rc, out, err = run("inject_memory", payload, home)
        data, why = parse(out)
        if data is None:
            mark("FAIL", f"3 주입 {agent}", f"{why} (rc={rc}, {err[:100]!r})")
            continue
        h = data.get("hookSpecificOutput", {})
        want = payload.get("hook_event_name") or payload.get("hookEventName")
        if h.get("hookEventName") != want:
            mark("FAIL", f"3 주입 {agent}", f"이벤트 이름 {h.get('hookEventName')} ≠ {want}")
        elif EXPECT_ATOM not in h.get("additionalContext", ""):
            mark("FAIL", f"3 주입 {agent}", f"'{EXPECT_ATOM}' 가 주입되지 않음")
        else:
            mark("OK", f"3 주입 {agent}", f"{want} → {len(h['additionalContext'])}자")
    # 걸려야 하는 입력: 빈 입력·깨진 JSON 은 조용히 exit 0
    for label, payload in (("빈 입력", b""), ("깨진 JSON", b"{not json")):
        rc, out, _ = run("inject_memory", payload, home)
        mark("OK" if rc == 0 and not out else "FAIL", f"3 주입 {label}", f"rc={rc}, 출력 {len(out)}자")


def check_session_start(home: Path):
    ss = {"hook_event_name": "SessionStart", "source": "startup"}
    for script, args in (("role_line", ()), ("retro_check", ()), ("open_items_line", ()), ("team_line", ()),
                         ("hub_git_sync", ("start",))):
        rc, out, err = run(script, ss, home, *args)
        data, why = parse(out)
        if rc != 0:
            mark("FAIL", f"4 {script}", f"rc={rc} {err[:100]!r}")
        elif data is None and why != "출력 없음":
            mark("FAIL", f"4 {script}", why)
        elif data is not None and "additionalContext" not in data.get("hookSpecificOutput", {}):
            mark("FAIL", f"4 {script}", "additionalContext 없음")
        else:
            note = "조용히 종료" if data is None else data["hookSpecificOutput"]["additionalContext"][:50]
            mark("OK", f"4 {script}", note)


def check_compact(home: Path):
    cases = [("gate", {"hookEventName": "Stop"}), ("gate", {"hook_event_name": "PostToolUse"}),
             ("snapshot", {"hook_event_name": "PreCompact"}), ("resume", b"")]
    bad = []
    for arg, payload in cases:
        rc, out, err = run("compact_handoff", payload, home, arg)
        if rc != 0:
            bad.append(f"{arg}: rc={rc} {err[:80]!r}")
    mark("FAIL" if bad else "OK", "5 compact_handoff(Claude Code 전용)",
         "; ".join(bad) or "다른 도구·빈 입력에서 조용히 종료")


def run_tool(script: str, *args, extra_env: dict | None = None):
    env = env_for(Path(tempfile.gettempdir()))
    env.pop("USERPROFILE", None); env.pop("HOME", None)
    env.update({k: v for k, v in os.environ.items() if k in ("USERPROFILE", "HOME")})
    if extra_env:
        env.update(extra_env)
    p = subprocess.run([sys.executable, str(ROOT / "tools" / script), *args], capture_output=True,
                       env=env, cwd=str(ROOT), timeout=60)
    return p.returncode, p.stdout.decode("utf-8", errors="replace")


def check_memory_system():
    rc, out = run_tool("lint_frontmatter.py")
    mark("OK" if rc == 0 else "FAIL", "8 머리말 검사(lint_frontmatter)", out.strip().splitlines()[-1] if out.strip() else f"rc={rc}")
    # 자기 시험: 일부러 망가뜨린 atom 이 든 임시 메모리에서는 실패해야 한다
    import shutil
    with tempfile.TemporaryDirectory() as t:
        mem = Path(t) / "memory"
        shutil.copytree(ROOT / "memory", mem)
        (mem / "broken_atom.md").write_text(
            "---\nname: other_name\ndescription: x\nmetadata:\n  type: diary\njit:\n  regex: \"(unclosed\"\n  score: high\n---\n",
            encoding="utf-8")
        rc2, out2 = run_tool("lint_frontmatter.py", extra_env={"HARNESS_MEMORY_DIR": str(mem)})
        caught = all(tag in out2 for tag in ("[NAME]", "[TYPE]", "[RX]", "[SCORE]"))
    mark("OK" if rc2 == 1 and caught else "FAIL", "8 머리말 검사 자기 시험",
         "망가뜨린 atom 의 NAME · TYPE · RX · SCORE 를 모두 잡음" if caught else f"놓침(rc={rc2}): {out2[-200:]!r}")
    rc, out = run_tool("build_manifest.py", "--check")
    mark("OK" if rc == 0 else "FAIL", "9 주입 목록 = atom 머리말(build_manifest --check)", out.strip()[:90])
    rc, out = run_tool("jit_check.py")
    mark("OK" if rc == 0 else "FAIL", "10 주입 점검(jit_check)", out.strip().splitlines()[-1] if out.strip() else f"rc={rc}")
    check_jit_check_selftest()
    rc, out = run_tool("atom_autoscore.py")
    mark("OK" if rc == 0 and "atom" in out else "FAIL", "11 점수 리포트(atom_autoscore, dry-run)",
         next((l for l in out.splitlines() if l.startswith("총 ")), f"rc={rc}"))
    se = (ROOT / ".claude/skills/session-end/SKILL.md").read_text(encoding="utf-8")
    ok_retro = (ROOT / ".claude/skills/retro/SKILL.md").exists() and "`retro` 스킬" in se
    mark("OK" if ok_retro else "FAIL", "12 회고 스킬(retro) · session-end 연결",
         "retro 스킬 있음 · session-end 가 가리킴" if ok_retro else "retro 스킬 없음 또는 연결 끊김")


def check_jit_check_selftest():
    """주입 점검 자기 시험 — 두 방향을 함께 본다(2026-12-14 외부 리뷰가 재현한 오탐).
    ① SCHEMA.md 예시 꼴 `status: pending   # 주석` 인 승격 대기 atom 은 일부러 주입하지 않으므로 누락이 아니다.
       예전 점검기는 줄을 날 글자로 비교해 이 꼴을 「절대 주입되지 않는다」로 잡았다.
    ② 주입 목록에 없는 활성 atom 은 반드시 잡는다(①만 고치다 진짜 누락을 놓치지 않게)."""
    import shutil
    with tempfile.TemporaryDirectory() as t:
        mem = Path(t) / "memory"
        shutil.copytree(ROOT / "memory", mem)
        pend = mem / "selfcheck_pending.md"
        pend.write_text("---\nname: selfcheck_pending\nstatus: pending   # 승격 대기(SCHEMA.md 예시 꼴)\n"
                        "jit:\n  regex: test\n---\n", encoding="utf-8")
        envm = {"HARNESS_MEMORY_DIR": str(mem)}
        run_tool("build_manifest.py", extra_env=envm)
        rc1, out1 = run_tool("jit_check.py", extra_env=envm)
        (mem / "selfcheck_unlisted.md").write_text(
            "---\nname: selfcheck_unlisted\ndescription: 자체검사용 — 주입 목록에 일부러 올리지 않은 활성 atom\n"
            "metadata:\n  type: feedback\njit:\n  regex: \"(자체검사 표지)\"\n  score: 50\n---\n\n본문\n", encoding="utf-8")
        rc2, out2 = run_tool("jit_check.py", extra_env=envm)
    ok1 = rc1 == 0 and pend.stem not in out1
    ok2 = rc2 == 1 and "selfcheck_unlisted" in out2
    note = ("주석 붙은 pending = 누락 아님 · 목록에 없는 활성 atom = 잡음" if ok1 and ok2 else
            f"주석 pending 오탐(rc={rc1})" if not ok1 else f"진짜 누락을 놓침(rc={rc2})")
    mark("OK" if ok1 and ok2 else "FAIL", "10 주입 점검 자기 시험", note)


def check_extras():
    # 13 상태 표시줄: 표본 세션 JSON 을 주면 한 줄을 그린다
    p = subprocess.run([sys.executable, str(ROOT / ".claude" / "statusline.py")],
                       input=json.dumps({"context_window": {"used_percentage": 42, "context_window_size": 200000,
                                                            "current_usage": {"input_tokens": 84000}}}).encode("utf-8"),
                       capture_output=True, env=dict(os.environ, COLUMNS="80"), timeout=30)
    out = p.stdout.decode("utf-8", errors="replace")
    mark("OK" if p.returncode == 0 and "42%" in out else "FAIL", "13 상태 표시줄(statusline)", "42% 막대 출력" if "42%" in out else f"rc={p.returncode} {out[:60]!r}")
    # 14 압축 인계 자체 시험
    p = subprocess.run([sys.executable, str(HOOKS / "test_compact_handoff_after_compact.py")], capture_output=True, timeout=60)
    out = p.stdout.decode("utf-8", errors="replace").strip()
    mark("OK" if p.returncode == 0 and "PASS" in out else "FAIL", "14 압축 인계 자체 시험", out[-80:])
    # 15 수신함 → 세션 요약: 임시 메모리에 한 줄 넣으면 요약에 그 줄이 나온다
    import shutil
    with tempfile.TemporaryDirectory() as t:
        mem = Path(t) / "memory"
        shutil.copytree(ROOT / "memory", mem)
        env = {"HARNESS_MEMORY_DIR": str(mem), "CLAUDE_TRANSCRIPT_DIR": str(Path(t) / "no_transcripts")}
        run_tool("retro_inbox.py", "2026-01-05", "수신함 시험 줄", extra_env=env)
        rc, out = run_tool("extract_session_digest.py", "2026-01-05", extra_env=env)
    mark("OK" if rc == 0 and "수신함 시험 줄" in out else "FAIL", "15 회고 수신함 → 세션 요약", "수신함 줄이 요약 맨 앞에 실림" if "수신함 시험 줄" in out else f"rc={rc} {out[:80]!r}")
    # 16 명령 6개
    need = ["memory", "memory-optimize", "scan-pii", "clean-repo", "explain", "sync"]
    miss = [n for n in need if not (ROOT / ".claude" / "commands" / f"{n}.md").exists()]
    mark("FAIL" if miss else "OK", "16 명령(.claude/commands)", f"없음: {miss}" if miss else f"{len(need)}개")


def check_rule_lifecycle():
    p = subprocess.run(
        [sys.executable, str(ROOT / "examples/rule-lifecycle/replay.py")],
        capture_output=True, timeout=60,
    )
    out = p.stdout.decode("utf-8", errors="replace").strip().splitlines()
    err = p.stderr.decode("utf-8", errors="replace").strip()
    mark("OK" if p.returncode == 0 else "FAIL", "17 규칙 수명주기",
         out[-1] if p.returncode == 0 and out else (err or f"rc={p.returncode}")[-300:])


def check_guards():
    p = subprocess.run([sys.executable, str(HOOKS / "test_guards.py")], capture_output=True, timeout=180)
    out = p.stdout.decode("utf-8", errors="replace").strip()
    last = out.splitlines()[-1] if out else f"rc={p.returncode}"
    mark("OK" if p.returncode == 0 and "PASS" in last else "FAIL", "18 안전 훅 · 남은 일 훅 자체 시험(test_guards)", last[-160:])


def check_docs():
    import shutil
    rc, out = run_tool("lint_docs.py")
    mark("OK" if rc == 0 else "FAIL", "19 문서 레이어 검사(lint_docs)", out.strip().splitlines()[-1] if out.strip() else f"rc={rc}")
    # 자기 시험: 위계가 거꾸로 선 문서 · 이름 · 상태 · 접두가 틀린 문서를 넣으면 잡아야 한다
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / "docs"
        shutil.copytree(ROOT / "docs", d)
        (d / "L1_bad.md").write_text("---\nname: other\ntitle: x\nlayer: L1\nstatus: done\nupdated: 2026-01-05\n"
                                     "parent: L2_calendar\n---\n", encoding="utf-8")
        (d / "L2_wrong.md").write_text("---\nname: L2_wrong\ntitle: y\nlayer: L3\nstatus: draft\nupdated: 2026-01-05\n"
                                       "parent: L2_calendar\n---\n", encoding="utf-8")
        rc2, out2 = run_tool("lint_docs.py", extra_env={"HARNESS_DOCS_DIR": str(d)})
        caught = all(tag in out2 for tag in ("[NAME]", "[STATUS]", "[UP]", "[PREFIX]"))
        mark("OK" if rc2 == 1 and caught else "FAIL", "19 문서 레이어 검사 자기 시험",
             "망가뜨린 문서의 NAME · STATUS · UP · PREFIX 를 모두 잡음" if caught else f"놓침(rc={rc2}): {out2[-200:]!r}")
        (d / "L1_bad.md").unlink()
        (d / "L2_wrong.md").unlink()
        env = {"HARNESS_DOCS_DIR": str(d)}
        rc3, out3 = run_tool("new_doc.py", "L2", "reminder", "알림 사양", "--parent", "L1_rules", extra_env=env)
        rc4, out4 = run_tool("lint_docs.py", extra_env=env)
        made = (d / "L2_reminder.md").is_file()
        mark("OK" if rc3 == 0 and made and rc4 == 0 else "FAIL", "19 새 문서(new_doc) → 검사 통과",
             "L2_reminder.md 생성 · 검사 통과" if made and rc4 == 0 else f"rc={rc3}/{rc4} {(out3 + out4)[-160:]!r}")
        # 올리기 · 내리기(doc_status) — 막혀야 하는 입력과 통과해야 하는 입력을 함께 넣는다
        oi = Path(t) / "memory" / "open_items"                    # 임시 남은 일 대장: 열린 항목 하나 · 닫힌 항목 하나
        oi.mkdir(parents=True)
        (oi / "slot-size.md").write_text("---\nname: slot-size\ntitle: \"주간 보기 시간 칸\"\nowner: me\nstatus: open\n"
                                         "created: 2026-01-05\n---\ndocs/L3_weekly_view.md 의 시간 칸을 정한다.\n", encoding="utf-8")
        (oi / "reminder-done.md").write_text("---\nname: reminder-done\ntitle: \"알림 문구\"\nowner: me\nstatus: done\n"
                                             "created: 2026-01-05\nresolved_by: \"시험\"\n---\nL2_reminder 에 적었다.\n", encoding="utf-8")
        env["HARNESS_MEMORY_DIR"] = str(Path(t) / "memory")

        def st(*a):
            return run_tool("doc_status.py", *a, extra_env=env)

        def fill(p: Path):
            contents = re.sub(r"^(## .+)$", r"\1\n\n- 시험 내용", p.read_text(encoding="utf-8"), flags=re.M)
            with p.open("w", encoding="utf-8", newline="\n") as f:
                f.write(contents)

        def text_of(name: str) -> str:
            return (d / f"{name}.md").read_text(encoding="utf-8")

        miss = []
        rc, o = st("promote", "L2_reminder", "--apply")                       # 빈 절이 남은 새 초안
        if not (rc == 1 and "[EMPTY]" in o and "status: draft" in text_of("L2_reminder")):
            miss.append("빈 절")
        run_tool("new_doc.py", "L3", "reminder_push", "알림 보내기", "--parent", "L2_reminder", extra_env=env)
        fill(d / "L3_reminder_push.md")
        rc, o = st("promote", "L3_reminder_push", "--apply")                  # 위 문서가 아직 초안
        if not (rc == 1 and "[UP]" in o):
            miss.append("위 문서 초안")
        rc, o = st("promote", "L3_weekly_view")                                # 열린 남은 일이 이름을 적은 초안
        if not (rc == 1 and "slot-size" in o and st("promote", "L3_weekly_view", "--ack-open")[0] == 0):
            miss.append("열린 남은 일 · --ack-open")
        fill(d / "L2_reminder.md")                                             # 닫힌 남은 일은 막지 않는다
        if not (st("promote", "L2_reminder", "--apply")[0] == 0 and st("promote", "L3_reminder_push", "--apply")[0] == 0
                and "status: confirmed" in text_of("L3_reminder_push") and "version: 1.0" in text_of("L3_reminder_push")):
            miss.append("채운 뒤 위 → 아래 순서로 올리기")
        mark("FAIL" if miss else "OK", "19 문서 올리기(doc_status promote)",
             f"놓침: {miss}" if miss else "빈 절 · 위 문서 초안 · 열린 남은 일을 막고, 채운 뒤 위 → 아래 순서로 확정 · 1.0")
        miss = []
        if st("retire", "L2_calendar", "--by", "L1_rules")[0] != 1:           # 다른 레이어로는 대신 못 한다
            miss.append("다른 레이어")
        rc, o = st("retire", "L2_calendar", "--drop")                         # 아래 문서가 있는데 폐기
        if not (rc == 1 and "L3_weekly_view" in o):
            miss.append("아래 문서가 있는데 폐기")
        rc, o = st("retire", "L2_calendar", "--by", "L2_reminder", "--apply")
        moved = "parent: L2_reminder" in text_of("L3_weekly_view") and "superseded_by: L2_reminder" in text_of("L2_calendar")
        rc_l = run_tool("lint_docs.py", extra_env=env)[0]
        rc_i = run_tool("doc_index.py", "--check", extra_env=env)[0]
        if not (rc == 0 and moved and rc_l == 0 and rc_i == 0):
            miss.append(f"대신 내리기(rc={rc} · 옮김={moved} · 검사={rc_l} · 목차={rc_i})")
        run_tool("new_doc.py", "L3", "month_view", "월간 보기", "--parent", "L2_calendar", extra_env=env)
        if "[RETIRED]" not in run_tool("lint_docs.py", extra_env=env)[1]:      # 내린 문서를 근거로 삼는 새 문서
            miss.append("내린 문서 근거 알림")
        mark("FAIL" if miss else "OK", "19 문서 내리기(doc_status retire)",
             f"놓침: {miss}" if miss else "다른 레이어 · 아래 문서 있는 폐기를 막고, 대신 내리면 아래 parent 가 옮겨져 검사 · 목차 통과 · 내린 문서 근거는 알림")
    rc, out = run_tool("doc_index.py", "--check")
    mark("OK" if rc == 0 else "FAIL", "19 문서 목차 = 머리말(doc_index --check)", out.strip()[:90])


def check_open_items():
    rc, out = run_tool("open_items.py", "check")
    mark("OK" if rc == 0 else "FAIL", "20 남은 일 대장(open_items check)", out.strip().splitlines()[-1] if out.strip() else f"rc={rc}")


def check_team():
    """21 팀 메모리(SCHEMA.md §8) — 팀 atom 주입 · 끄기 · 사람 특정 · 만들기 · 점검기가 팀 쪽을 실제로 잡는지.
    각 시험은 걸려야 하는 입력과 걸리면 안 되는 입력을 함께 넣는다."""
    import shutil
    with tempfile.TemporaryDirectory() as t:
        home = Path(t) / "home"
        home.mkdir()

        def hook(script, payload, extra=None, cwd=None):
            env = env_for(home)
            env["HARNESS_MEMORY_DIR"] = str(sample_memory(home))
            env.update(extra or {})
            pr = subprocess.run([sys.executable, str(HOOKS / f"{script}.py")],
                                input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                capture_output=True, env=env, cwd=str(cwd or ROOT), timeout=60)
            data, _ = parse(pr.stdout.decode("utf-8", errors="replace").strip())
            return (data or {}).get("hookSpecificOutput", {}).get("additionalContext", "")

        mem2, team2 = Path(t) / "memory", Path(t) / "team_memory"
        shutil.copytree(ROOT / "memory", mem2)
        shutil.copytree(ROOT / "examples" / "team_memory", team2)
        on_env = {"HARNESS_TEAM_DIR": str(team2)}
        up = {"hook_event_name": "UserPromptSubmit"}
        ss = {"hook_event_name": "SessionStart"}
        commit_req = "이번 변경 커밋 메시지 써 줘"

        # ⓪ 기본 꺼짐: 팀 폴더가 없는 빈 개인 프로젝트 · 키트 폴더에서 기본 설정으로 돌리면 팀 층이 하나도 안 보여야 한다
        #    (2026-12-14 외부 리뷰: 예전에는 키트 안 예시로 넘어가 가상 팀원 문구와 예시 팀 규칙이 떴다)
        empty = Path(t) / "empty-personal-project"
        empty.mkdir()
        proj = {"CLAUDE_PROJECT_DIR": str(empty)}
        d_inject = hook("inject_memory", {**up, "prompt": commit_req}, proj, cwd=empty)
        d_line = hook("team_line", {**ss, "cwd": str(empty)}, proj, cwd=empty)
        kit = Path(t) / "kit"
        kit.mkdir()
        shutil.copytree(ROOT / "examples" / "team_memory", kit / "examples" / "team_memory")
        k_inject = hook("inject_memory", {**up, "prompt": commit_req}, cwd=kit)
        k_line = hook("team_line", {**ss, "cwd": "."}, cwd=kit)
        ok = "[팀]" not in d_inject and d_line == "" and "[팀]" not in k_inject and k_line == ""
        mark("OK" if ok else "FAIL", "21 팀 메모리 기본 꺼짐(빈 개인 프로젝트 · 키트 폴더)",
             "팀 규칙 주입 0 · 세션 시작 줄 없음 — 켜려면 프로젝트에 team_memory/" if ok else
             f"빈 프로젝트 주입={'[팀]' in d_inject} 줄={d_line[:30]!r} · 키트 주입={'[팀]' in k_inject} 줄={k_line[:30]!r}")

        # ① 켠 뒤 주입: 커밋 요청 = 팀 atom 이 [팀] 으로 들어감 · 다른 요청 = 안 들어감 · off = 안 들어감
        on = hook("inject_memory", {**up, "prompt": commit_req}, on_env)
        off = hook("inject_memory", {**up, "prompt": commit_req}, {"HARNESS_TEAM_DIR": "off"})
        other = hook("inject_memory", {**up, "prompt": SAMPLE_PROMPT}, on_env)
        ok = "[팀] team_commit_name_tag" in on and "[팀]" not in off and "[팀]" not in other and EXPECT_ATOM in other
        mark("OK" if ok else "FAIL", "21 팀 atom 주입(켠 뒤, 개인 목록과 함께)",
             "커밋 요청 = [팀] 주입 · 다른 요청 = 안 들어감 · HARNESS_TEAM_DIR=off = 꺼짐" if ok else
             f"on={'[팀]' in on} off={'[팀]' in off} other={'[팀]' in other}")

        # ② 세션 시작 줄(켠 뒤): 단서 맞음 = 그 사람 스타일 · 단서 없음 = 묻기 · 단서 둘 = 묻기 · off = 조용
        work = Path(t) / "side-project-a"
        work.mkdir()
        named = hook("team_line", {**ss, "cwd": str(work)}, on_env)
        nobody = hook("team_line", {**ss, "cwd": "."}, on_env)
        users = team2 / "users.md"
        users.write_text(users.read_text(encoding="utf-8") + "| member-b | side-project | 단서 겹침 시험 |\n", encoding="utf-8")
        both = hook("team_line", {**ss, "cwd": str(work)}, on_env)
        quiet = hook("team_line", ss, {"HARNESS_TEAM_DIR": "off"})
        ok = ("이 세션 = member-a" in named and "협업 스타일" in named and "추측하지 말고 묻는다" in nobody
              and "둘 이상" in both and "추측하지 말고 묻는다" in both and quiet == "")
        mark("OK" if ok else "FAIL", "21 팀 세션 시작 줄(team_line)",
             "단서 맞음 = 그 사람 스타일 · 단서 없음 · 둘 = 묻기 · 끔 = 조용" if ok else
             f"named={named[:40]!r} nobody={nobody[:40]!r} both={both[:40]!r} quiet={quiet[:20]!r}")

        # ③ 만들기 → 목록 → 점검: new_atom --team 이 팀 폴더에 「팀」 · 60 으로 만들고, 목록에 오르면 점검 통과
        envt = {"HARNESS_MEMORY_DIR": str(mem2), "HARNESS_TEAM_DIR": str(team2)}
        rc1, out1 = run_tool("new_atom.py", "feedback", "team_selfcheck_made", "자체검사용 팀 atom", "--regex", "자체검사 표지",
                             "--team", extra_env=envt)
        made = team2 / "atoms" / "team_selfcheck_made.md"
        text = made.read_text(encoding="utf-8") if made.exists() else ""
        run_tool("build_manifest.py", extra_env=envt)
        listed = "team_selfcheck_made" in (team2 / "_jit_manifest.json").read_text(encoding="utf-8")
        rc2, out2 = run_tool("jit_check.py", extra_env=envt)
        ok = rc1 == 0 and "scope: 팀" in text and "score: 60" in text and listed and rc2 == 0
        mark("OK" if ok else "FAIL", "21 팀 atom 만들기 → 목록 → 점검(new_atom --team)",
             "팀 폴더에 범위 팀 · 점수 60 · 팀 목록에 오름 · 점검 통과" if ok else
             f"rc={rc1} 범위·점수={'scope: 팀' in text and 'score: 60' in text} 목록={listed} 점검 rc={rc2} {out2[-120:]!r}")

        # ④ 점검기 자기 시험: 팀 목록에 없는 팀 atom = jit_check 가 잡음 · 팀 atom 이 개인 atom 을 가리킴 = lint 가 잡음
        (team2 / "atoms" / "team_selfcheck_unlisted.md").write_text(
            "---\nname: team_selfcheck_unlisted\ndescription: 자체검사용 — 목록에 일부러 올리지 않은 팀 atom\n"
            "metadata:\n  type: feedback\njit:\n  regex: \"(자체검사 표지 둘)\"\n  score: 60\n"
            "related: [collab_rules]\n---\n\n본문\n", encoding="utf-8")
        rc3, out3 = run_tool("jit_check.py", extra_env=envt)
        rc4, out4 = run_tool("lint_frontmatter.py", extra_env=envt)
        ok = (rc3 == 1 and "team_selfcheck_unlisted" in out3
              and rc4 == 1 and "[REL]" in out4 and "team_selfcheck_unlisted" in out4)
        mark("OK" if ok else "FAIL", "21 팀 점검 자기 시험(빠진 팀 atom · 팀 → 개인 related)",
             "jit_check · lint_frontmatter 가 모두 잡음" if ok else f"jit_check rc={rc3} · lint rc={rc4} {out4[-120:]!r}")

    # ⑤ 예시 폴더 점검: 기본 꺼짐이라 8 · 9 · 10번이 예시를 보지 않는다. 예시가 낡지 않게 경로로 직접 본다(읽기만).
    ex = {"HARNESS_TEAM_DIR": str(ROOT / "examples" / "team_memory")}
    r1, o1 = run_tool("lint_frontmatter.py", extra_env=ex)
    r2, o2 = run_tool("build_manifest.py", "--check", extra_env=ex)
    r3, o3 = run_tool("jit_check.py", extra_env=ex)
    ok = r1 == 0 and r2 == 0 and r3 == 0 and "팀 주입 목록" in o2 and "7. 팀 주입 목록" in o3
    mark("OK" if ok else "FAIL", "21 팀 예시(examples/team_memory) 머리말 · 목록 · 점검",
         "머리말 검사 · 팀 목록 = 머리말 · 주입 점검 모두 통과" if ok else f"lint rc={r1} · 목록 rc={r2} · 점검 rc={r3}")


def check_rule_report():
    """실제 훅을 임시 폴더에서 돌려 기록을 만들고, 보고에 나와야 하는 것과 나오면 안 되는 것을 함께 본다."""
    import shutil
    from datetime import date, datetime, timedelta
    with tempfile.TemporaryDirectory() as t:
        mem, hooks = Path(t, "memory"), Path(t, ".claude", "hooks")
        mem.mkdir()
        hooks.mkdir(parents=True)
        shutil.copy(HOOKS / "inject_memory.py", hooks)
        today = date.today()

        def atom(name, regex, extra=""):
            (mem / f"{name}.md").write_text(
                f"---\nname: {name}\ndescription: 시험\nmetadata:\n  type: feedback\njit:\n  regex: \"{regex}\"\n{extra}---\n본문\n",
                encoding="utf-8")
        atom("r_always", ".")
        atom("r_pay", "결제 검토|환불", f"review_after: {today}\n")                             # 오늘 = 다시 볼 때
        atom("r_pay_all", "결제", f"review_after: {today + timedelta(days=1)}\n")              # 내일 = 아직
        atom("r_linked", "결제", "related: [r_pay, r_pay_all]\n")                              # 서로 적은 짝 = 후보 아님
        atom("r_never", "안쓰는말", f"created: {today}\n")
        atom("r_ship_a", "배송[0-9]")                                                         # 낱말 겹침은 못 보지만 기록으로 잡힌다
        atom("r_ship_b", "배송.번")
        env = {"HARNESS_MEMORY_DIR": str(mem), "HARNESS_TEAM_DIR": "off"}
        rc, out = run_tool("build_manifest.py", extra_env=env)
        man = mem / "_jit_manifest.json"
        data = json.loads(man.read_text(encoding="utf-8"))
        data["config"]["max_matches"] = 9
        man.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        henv = env_for(Path(t))
        henv.update(env)
        henv.pop("HARNESS_INJECTION_LOG")               # 여기서는 기록 자체가 시험 대상이다(임시 폴더에 쌓인다)
        for text in ["결제 검토 비밀문장"] * 2 + ["배송1번"] * 3:
            subprocess.run([sys.executable, str(hooks / "inject_memory.py")], capture_output=True, env=henv, timeout=60,
                           input=json.dumps({"prompt": text, "hook_event_name": "UserPromptSubmit"}).encode("utf-8"))
        log = hooks / "_injection_log.txt"
        no_text = log.is_file() and "비밀문장" not in log.read_text(encoding="utf-8")   # 기본값은 요청 글을 기록하지 않는다
        old = (datetime.now().astimezone() - timedelta(days=60)).isoformat(timespec="seconds")
        with log.open("a", encoding="utf-8", newline="\n") as f:
            f.write(f"{old} | hits: r_never | prompt_head: 오래된 기록\n깨진 줄\n")
        before = {p: p.read_bytes() for p in Path(t).rglob("*") if p.is_file()}
        rc, out = run_tool("rule_report.py", "--log", str(log), extra_env=env)
        same = before == {p: p.read_bytes() for p in Path(t).rglob("*") if p.is_file()}
        part = re.split(r"(?m)^(?=[1-4]\. )", out)
        s1, s2, s3, s4 = part[1:5] if len(part) == 5 else ("",) * 4
        want = {
            "횟수": rc == 0 and "요청 5건" in s1 and re.search(r"5회  r_always ", s1) and re.search(r"2회  r_pay ", s1),
            "깨진 줄": "읽지 못한 기록 1줄" in s1,
            "기간 밖 기록 · 0회": "1건 / 목록 7건" in s2 and "r_never" in s2 and "새로 만든" in s2,
            "다시 볼 때": "3. 다시 볼 때  1건" in s3 and "r_pay  " in s3 and "r_pay_all" not in s3,
            "충돌 후보": "2짝" in s4 and "r_pay ↔ r_pay_all  함께 2회 · 겹치는 조건: 결제 검토" in s4
                        and "r_ship_a ↔ r_ship_b  함께 3회" in s4 and "r_linked" not in s4 and "r_always" not in s4,
            "요청 글 숨김": "비밀문장" not in out,
            "기록에 요청 글 없음": no_text,
            "읽기 전용": same,
        }
        bad = [k for k, v in want.items() if not v]
        mark("FAIL" if bad else "OK", "22 규칙 보고(rule_report)",
             f"어긋남: {bad} {out[-400:]!r}" if bad else "훅 기록 → 횟수 · 0회 · 다시 볼 때 · 충돌 후보, 빼야 할 것은 빠짐 · 요청 글 숨김 · 쓴 것 없음")
        # 기록이 없으면 0회 규칙을 단정하지 않는다
        rc, out = run_tool("rule_report.py", "--log", str(Path(t, "none.txt")), extra_env=env)
        ok_none = rc == 0 and "0건 / 목록 7건  (기간 안 기록이 없어" in out and "기록 파일이 없다" in out
        # 머리말 검사: 날짜가 된 규칙은 알림(통과), 틀린 날짜는 오류
        rc1, out1 = run_tool("lint_frontmatter.py", extra_env=env)
        atom("r_never", "안쓰는말", "review_after: 2026-02-30\n")
        rc2, out2 = run_tool("lint_frontmatter.py", extra_env=env)
        ok = ok_none and rc1 == 0 and out1.count("[REVIEW]") == 1 and rc2 == 1 and out2.count("[DATE]") == 1
        mark("OK" if ok else "FAIL", "22 기록 없음 · 다시 볼 날짜 검사",
             "기록이 없으면 판단 안 함 · 날짜가 된 규칙은 알림 · 없는 날짜(02-30)는 오류" if ok else f"rc={rc},{rc1},{rc2} {out[-200:]!r} {out2[-200:]!r}")


def check_mirrors():
    sys.path.insert(0, str(ROOT / "tools"))
    import sync_agent_docs  # noqa: E402
    stale = sync_agent_docs.sync(check_only=True)
    mark("FAIL" if stale else "OK", "6 지침 사본 AGENTS.md · GEMINI.md",
         f"어긋남: {stale} → python tools/sync_agent_docs.py" if stale else "CLAUDE.md 와 일치")


def gate_scan(base: Path) -> list[str]:
    hits = []
    for p in base.rglob("*"):
        if not p.is_file() or ".git" in p.parts or p.name == "kit_selfcheck.py" or p.suffix in (".gz", ".png"):
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for label, rx in GATE:
            m = rx.search(text)
            if m:
                hits.append(f"{p.relative_to(base)}: {label} {m.group(0)[:30]}")
    return hits


def check_gate():
    with tempfile.TemporaryDirectory() as t:            # 자기 시험: 걸려야 하는 입력
        Path(t, "probe.md").write_text("연락 someone@gmail.com · C:\\Users\\someone\\x", encoding="utf-8")
        probe = len(gate_scan(Path(t)))
    hits = gate_scan(ROOT)
    if probe < 2:
        mark("FAIL", "7 공개 게이트", f"자기 시험 실패(걸린 {probe}/2) — 검사가 돌지 않음")
    else:
        mark("FAIL" if hits else "OK", "7 공개 게이트", "; ".join(hits[:5]) or "이메일·전화·홈 경로·토큰 0건(자기 시험 2/2 통과)")


def main() -> int:
    log = HOOKS / "_injection_log.txt"
    log_before = log.read_bytes() if log.exists() else None
    check_compile()
    check_configs()
    with tempfile.TemporaryDirectory() as t:
        home = Path(t)
        check_inject(home)
        check_session_start(home)
        check_compact(home)
    check_memory_system()
    check_extras()
    check_rule_lifecycle()
    check_guards()
    check_docs()
    check_open_items()
    check_team()
    check_rule_report()
    log_after = log.read_bytes() if log.exists() else None
    mark("OK" if log_after == log_before else "FAIL", "22 자체검사가 주입 기록을 건드리지 않음",
         "검사 전후 같음" if log_after == log_before else "검사 중 기록이 늘었다(다른 세션이 이 폴더에서 돌고 있으면 닫고 다시)")
    check_mirrors()
    check_gate()
    for state, item, note in results:
        print(f"{'✅' if state == 'OK' else '❌'} {item} — {note}")
    fails = sum(1 for s, _, _ in results if s != "OK")
    print(f"\n{'전부 통과' if not fails else f'실패 {fails}건'} ({len(results)}항목)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
