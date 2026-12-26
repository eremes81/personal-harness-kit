#!/usr/bin/env python3
"""규칙 차림표(rule_menu_chars) 비교 시험. 기본은 모델 호출 없이 정규식 주입만 채점한다.

--live 는 요청 하나마다 새 Claude Code 세션을 열고(claude -p, 훅은 임시 폴더의 실제 훅), 모델이 어느 규칙 파일을
읽었는지 도구 호출 기록에서 센다. 전달 = 훅이 본문을 넣은 규칙 + 모델이 Read 로 연 규칙 파일.
문항 유형과 정답은 모델에 주지 않는다. 사용자 설정 · 전역 지침은 읽지 않게 하고(--setting-sources project) 도구는 Read 만 준다.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
RULES = json.loads((HERE / "rules.json").read_text(encoding="utf-8"))
IDS = [r["id"] for r in RULES]


def fixture(root, menu, every=0):
    hooks, mem = root / ".claude/hooks", root / "memory"
    hooks.mkdir(parents=True)
    mem.mkdir()
    shutil.copyfile(KIT / ".claude/hooks/inject_memory.py", hooks / "inject_memory.py")
    for r in RULES:
        (mem / (r["id"] + ".md")).write_text("# %s\n%s\n" % (r["id"], r["body"]), encoding="utf-8")
    atoms = [dict(name=r["id"], path=r["id"] + ".md", regex=r["regex"], score=50, description=r["description"]) for r in RULES]
    cfg = dict(max_matches=3, max_atom_body=6000, max_total_chars=9000, log_enabled=False, rule_menu_chars=menu, reinject_every=every)
    (mem / "_jit_manifest.json").write_text(json.dumps(dict(atoms=atoms, config=cfg), ensure_ascii=False), encoding="utf-8")
    command = '"%s" "%s"' % (Path(sys.executable).as_posix(), (hooks / "inject_memory.py").as_posix())
    (root / ".claude/settings.json").write_text(json.dumps(
        {"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": command}]}]}}), encoding="utf-8")


def environment(root):
    env = dict(os.environ, HARNESS_MEMORY_DIR=str(root / "memory"), HARNESS_TEAM_DIR="off", PYTHONUTF8="1")
    for key in ("MEMORY_INJECT_ROLE", "CLAUDE_MEMORY_PROJECT_KEY"):
        env.pop(key, None)
    return env


def injected(root, prompt):
    p = subprocess.run([sys.executable, "-B", str(root / ".claude/hooks/inject_memory.py")], capture_output=True, timeout=30,
                       env=environment(root), input=json.dumps({"prompt": prompt}).encode("utf-8"), check=True)
    text = json.loads(p.stdout.decode("utf-8"))["hookSpecificOutput"]["additionalContext"] if p.stdout.strip() else ""
    return re.findall(r"=== \[JIT Inject\] (\S+) \(role", text), len(text)


WARMUP = ("What is 17 times 3? Reply with the number only.", "Name one primary color. One word only.")


def converse(command, root, prompts):
    """한 세션에 차례로 보낸다. 앞 답이 끝난 뒤 다음 요청을 보내고, 마지막 요청 뒤의 기록만 돌려준다."""
    with tempfile.TemporaryFile() as err:
        p = subprocess.Popen(command + ["--input-format", "stream-json"], cwd=str(root), env=environment(root),
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err)
        timer = threading.Timer(240, p.kill)
        timer.start()
        earlier, last = b"", b""
        try:
            for prompt in prompts:
                earlier, last = earlier + last, b""
                message = {"type": "user", "message": {"role": "user", "content": prompt}}
                p.stdin.write(json.dumps(message, ensure_ascii=False).encode("utf-8") + b"\n")
                p.stdin.flush()
                for line in p.stdout:
                    last += line
                    if b'"type":"result"' in line:
                        break
            p.stdin.close()
            p.wait(30)
        except OSError:
            pass
        finally:
            timer.cancel()
            p.kill()
        return earlier, last, p.returncode


def live(root, prompt, model, later=False):
    """(읽은 규칙, 차림표가 세션에 닿았나, 오류). later = 무관한 요청 두 번 뒤에 묻는다."""
    claude = shutil.which("claude")
    if not claude:
        raise SystemExit("claude 를 찾지 못했습니다")
    command = [claude, "-p", "--model", model, "--setting-sources", "project", "--strict-mcp-config", "--tools", "Read",
               "--max-turns", "6", "--no-session-persistence", "--output-format", "stream-json", "--verbose",
               "--include-hook-events"]
    if later:
        earlier, stdout, code = converse(command, root, [*WARMUP, prompt])
        # 차림표는 첫 요청에서 한 번만 나갔어야 한다. 마지막 요청에 다시 나갔으면 시험 조건이 틀린 것이다.
        if earlier.decode("utf-8", "replace").count("규칙 차림표") == 0 or "규칙 차림표" in stdout.decode("utf-8", "replace"):
            return [], False, "menu timing"
    else:
        p = subprocess.run(command, cwd=str(root), env=environment(root), input=prompt.encode("utf-8"), capture_output=True,
                           timeout=240)
        stdout, code = p.stdout, p.returncode
    read, menu, done = [], later, None
    for line in stdout.decode("utf-8", "replace").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "system" and e.get("subtype") == "hook_response" and "규칙 차림표" in json.dumps(e, ensure_ascii=False):
            menu = True
        if e.get("type") == "assistant":
            for c in e["message"].get("content", []):
                if c.get("type") == "tool_use" and c.get("name") == "Read":
                    path = Path(str(c["input"].get("file_path", "")).replace("\\", "/"))
                    if path.parent.name == "memory" and path.stem in IDS and path.stem not in read:
                        read.append(path.stem)
        if e.get("type") == "result":
            done = e
    error = None if done and not done.get("is_error") else (done or {}).get("subtype") or "exit %s" % code
    return read, menu, error


def score(rows, key):
    tp = sum(len(set(r[key]) & set(r["gold"])) for r in rows)
    fp = sum(len(set(r[key]) - set(r["gold"])) for r in rows)
    need = sum(len(r["gold"]) for r in rows)
    none = [r for r in rows if not r["gold"]]
    return dict(prompts=len(rows), tp=tp, fp=fp, fn=need - tp, precision=round(tp / (tp + fp), 4) if tp + fp else None,
                recall=round(tp / need, 4) if need else None, exact=sum(set(r[key]) == set(r["gold"]) for r in rows),
                no_rule_prompts=len(none), no_rule_prompts_with_fp=sum(bool(r[key]) for r in none))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cases", type=Path, default=HERE / "cases.psv")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--later", action="store_true", help="차림표가 나간 뒤 무관한 요청 두 번을 지나 묻는다(reinject_every=20)")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    raw = a.cases.read_bytes()
    lines = raw.decode("utf-8").splitlines()
    assert lines[0] == "id|language|category|gold|prompt"
    rows = []
    for line in lines[1:]:
        i, lang, cat, gold, prompt = line.split("|", 4)
        gold = [g for g in gold.split(",") if g]
        assert set(gold) <= set(IDS) and len(gold) <= 3, line
        rows.append(dict(id=i, language=lang, category=cat, gold=gold, prompt=prompt))
    rows = rows[:a.limit]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as t:
        plain, menu = Path(t, "plain"), Path(t, "menu")
        fixture(plain, 0)
        fixture(menu, 2000, 20 if a.later else 0)

        def one(r):
            r["regex"], r["regex_chars"] = injected(plain, r["prompt"])
            again, r["menu_chars"] = injected(menu, r["prompt"])
            assert again == r["regex"], r["id"]           # 차림표를 켜도 정규식 주입은 같아야 한다
            if a.live:
                r["read"], r["menu_seen"], r["error"] = live(menu, r["prompt"], a.model, a.later)
                r["menu"] = sorted(set(r["regex"]) | set(r["read"]))
            return r
        with ThreadPoolExecutor(a.jobs) as pool:
            rows = list(pool.map(one, rows))
    out = dict(cases_sha256=hashlib.sha256(raw).hexdigest(), model=a.model if a.live else None, later=a.later, regex=score(rows, "regex"))
    out["regex"]["context_chars"] = sum(r["regex_chars"] for r in rows)
    if a.live:
        ok = [r for r in rows if not r["error"] and r["menu_seen"]]
        out.update(menu=score(ok, "menu"), regex_same_prompts=score(ok, "regex"), excluded=[(r["id"], r["error"]) for r in rows if r not in ok])
        out["menu"]["context_chars"] = sum(r["menu_chars"] for r in ok)
        out["by_language"] = {k: score([r for r in ok if r["language"] == k], "menu") for k in sorted({r["language"] for r in ok})}
        out["by_category"] = {k: score([r for r in ok if r["category"] == k], "menu") for k in sorted({r["category"] for r in ok})}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if a.json:
        a.json.write_bytes((json.dumps(dict(out, rows=rows), ensure_ascii=False, indent=1) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
