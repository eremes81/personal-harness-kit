"""_shell.py — PreToolUse 안전 훅(지금은 revert_guard)이 쓰는 명령 해석 · 출력 도우미.

훅이 아니다(설정에 등록하지 않는다). 같은 폴더의 훅이 import 한다.
무엇을 하나
  - 명령 글에서 heredoc 본문을 걷어 내고(본문 속 「git restore」 글자는 명령이 아니다),
    따옴표 밖의 ; && || | & 줄바꿈으로 명령을 나눈 뒤 낱말로 자른다(커밋 메시지 속 글자도 명령이 아니다).
  - 명령 치환 안쪽도 검사하고 바깥 명령에는 치환값을 한 낱말로 남긴다.
  - 나눈 명령에서 git · svn 호출을 찾아 (작업 폴더, 하위 명령, 인자)로 돌려준다. cd · git -C 를 따라간다.
  - Claude Code PreToolUse 결정(ask · deny)을 stdout JSON 으로 낸다.
안 보는 것: 변수 · 명령 치환($VAR, $(…))의 실제 값, 다른 프로그램(python 등) 안에서 부르는 git, 별칭(alias).
  xargs 는 Bash 의 옵션 없는 xargs git … -- 경로 전달만 본다. 옵션·치환식·입력 스트림은 해석하지 않는다.
  변수로 조립한 명령, 따옴표 안의 명령 치환, 복잡한 중첩·이스케이프, 스크립트 파일 본문과 지원하지 않는 실행기 옵션은 풀지 않는다.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HEREDOC_RX = re.compile(r"(?<!<)<<(?!<)-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
ENV_ASSIGN_RX = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
WRAPPERS = {"command", "env", "nohup", "time", "&", "!", "{", "if", "while", "then", "else", "do", "exec"}
WRAPPER_FLAGS = {"env": {"-i", "--ignore-environment"}, "command": {"-p"}, "time": {"-p"}}
# 인자를 하나 더 소비하는 옵션. 붙여 쓴 옵션(-oL, --signal=KILL 등)은 한 낱말이다.
WRAPPER_OPTIONS = {
    "timeout": {"-k", "--kill-after", "-s", "--signal"},
    "nice": {"-n", "--adjustment"},
    "stdbuf": {"-i", "-o", "-e", "--input", "--output", "--error"},
    "setsid": set(),
    "sudo": {"-u", "--user", "-g", "--group"},
}
REDIRECT = re.compile(r"""(?:\d+|\*)?(?:[<>]&(?:\d+|-)|>>?\s*(?:"[^"]*"|'[^']*'|[^\s;|&(){}<>]+))""")
CD_PROGS = {"cd", "pushd", "set-location", "sl", "chdir"}


def read_payload() -> dict:
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        data = json.loads(raw) if raw.strip() else {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def command_of(payload: dict) -> tuple[str, str]:
    """(명령 글, 도구 이름). Bash · PowerShell 도구가 아니거나 명령이 없으면 ("", 이름)."""
    tool = str(payload.get("tool_name") or payload.get("toolName") or "")
    ti = payload.get("tool_input") or payload.get("toolInput") or {}
    cmd = ti.get("command") if isinstance(ti, dict) else None
    return (cmd if isinstance(cmd, str) else ""), tool


def strip_heredocs(cmd: str) -> str:
    lines, out, i = cmd.split("\n"), [], 0
    while i < len(lines):
        out.append(lines[i])
        delims = [m.group(2) for m in HEREDOC_RX.finditer(lines[i])]
        i += 1
        for d in delims:
            while i < len(lines) and lines[i].strip() != d:
                i += 1
            i += 1
    return "\n".join(out)


def split_commands(cmd: str, powershell: bool = False) -> list[list[str]]:
    """따옴표 밖의 구분자로 나눈 명령마다 낱말 목록."""
    cmd = strip_heredocs(cmd)
    segs, buf, quote, i = [], [], "", 0
    groups = []  # 닫는 기호와 치환이 끝나면 이어 쓸 바깥 명령
    esc = "`" if powershell else "\\"
    while i < len(cmd):
        c = cmd[i]
        if quote:
            buf.append(c)
            if c == esc and quote == '"' and i + 1 < len(cmd):
                buf.append(cmd[i + 1])
                i += 2
                continue
            if c == quote:
                quote = ""
            i += 1
            continue
        if c in "'\"":
            quote = c
        elif c == esc and i + 1 < len(cmd):
            buf += [c, cmd[i + 1]]
            i += 2
            continue
        elif c in "()" or (powershell and c in "{}") or (not powershell and c == "`"):
            if groups and groups[-1][0] == c:
                _, outer = groups.pop()
                segs.extend(["".join(buf), ")"])
                buf = outer if outer is not None else []
            elif c in "({`":
                # $(…) · 역따옴표 · PowerShell 인자 (…): 안쪽을 별도로 검사한 뒤
                # 원래 인자 위치에 동적 값 하나를 남긴다. --source= 같은 접두어도 보존한다.
                dollar = c == "(" and bool(buf) and buf[-1] == "$"
                if dollar:
                    buf.pop()
                if dollar or c == "`" or (powershell and c == "(" and "".join(buf).strip()):
                    buf.append("$SUBSTITUTION")
                    outer = buf
                else:
                    segs.append("".join(buf))
                    outer = None
                groups.append(({"(": ")", "{": "}", "`": "`"}[c], outer))
                segs.append("(")
                buf = []
            else:
                segs.append("".join(buf))
                buf = []
            i += 1
            continue
        elif c in "<>" or ((c.isdigit() or (powershell and c == "*")) and (not buf or buf[-1].isspace())):
            redirect = REDIRECT.match(cmd, i)
            if redirect:
                buf.append(" ")
                i = redirect.end()
                continue
        elif c in ";|&\n":
            segs.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(c)
        i += 1
    segs.append("".join(buf))
    out = []
    for s in segs:
        s = s.strip()
        if not s:
            continue
        try:
            toks = shlex.split(s, posix=not powershell)
            if powershell:
                toks = [t[1:-1] if len(t) >= 2 and t[0] == t[-1] and t[0] in "'\"" else t for t in toks]
        except ValueError:
            toks = s.split()
        out.append(toks)
    return out


def to_local_path(p: str) -> str:
    """Git Bash 꼴 /c/work → C:/work (Windows 에서만)."""
    if os.name == "nt":
        m = re.match(r"^/([a-zA-Z])(/.*)?$", p)
        if m:
            return f"{m.group(1).upper()}:{m.group(2) or '/'}"
    return p


def resolve(base: str, p: str) -> str:
    p = os.path.expanduser(to_local_path(p))
    return os.path.normpath(p if os.path.isabs(p) else os.path.join(base, p))


def _unwrap(toks):
    """명령 앞의 환경변수·실행기만 벗긴다. echo 등 일반 명령의 인자는 다시 해석하지 않는다."""
    j = 0
    while j < len(toks):
        prog = os.path.basename(toks[j]).lower()
        prog = prog[:-4] if prog.endswith(".exe") else prog
        j += 1
        if ENV_ASSIGN_RX.match(toks[j - 1]) or prog in WRAPPERS:
            if j < len(toks) and toks[j] in WRAPPER_FLAGS.get(prog, ()):
                j += 1
            continue
        if prog not in WRAPPER_OPTIONS:
            return prog, toks[j:]
        while j < len(toks) and toks[j].startswith("-"):
            flag = toks[j]
            j += 2 if flag in WRAPPER_OPTIONS[prog] else 1
            if flag == "--":
                break
        if prog == "timeout":
            if j >= len(toks) or not re.fullmatch(r"\d+(?:\.\d+)?[smhd]?", toks[j]):
                break
            j += 1
    return "", []


def calls(cmd: str, cwd: str, powershell: bool = False):
    """(작업 폴더, 'git' | 'svn', 하위 명령, 인자 목록)을 차례로 낸다."""
    # -C 의 대상이 동적이면 작업 폴더를 추측하지 않고 None 을 넘긴다.
    stack = []
    for toks in split_commands(cmd, powershell):
        if toks == ["("]:
            stack.append(cwd)
            continue
        if toks == [")"]:
            if stack:
                cwd = stack.pop()
            continue
        prog, rest = _unwrap(toks)
        if prog in ("sh", "bash", "dash", "zsh") and len(rest) >= 2 and rest[0] in ("-c", "-lc"):
            yield from calls(rest[1], cwd)
            continue
        if prog == "eval" and rest:
            yield from calls(" ".join(rest), cwd)
            continue
        if prog in ("powershell", "pwsh"):
            for k, arg in enumerate(rest):
                if arg.lower() in ("-command", "-c"):
                    yield from calls(" ".join(rest[k + 1:]), cwd, powershell=True)
                    break
                if arg.lower() in ("-file", "-f"):
                    break
            continue
        if prog == "cmd" and rest and rest[0].lower() == "/c":
            yield from calls(" ".join(rest[1:]), cwd, powershell=True)
            continue
        if prog in CD_PROGS:
            target = next((t for t in rest if not t.startswith("-") and t.lower() != "/d"), None)
            if target and "$" not in target:
                cwd = resolve(cwd, target)
            continue
        if not powershell and prog == "xargs" and rest[:1] == ["git"] and "--" in rest:
            # 입력으로 붙는 경로를 알 수 없으므로 동적 대상 하나로 표시한다.
            prog, rest = "git", [*rest[1:], "$XARGS"]
        if prog == "git":
            gcwd, k = cwd, 0
            while k < len(rest) and rest[k].startswith("-"):
                if rest[k] == "-C" and k + 1 < len(rest):
                    target = rest[k + 1]
                    gcwd = None if gcwd is None or has_dynamic([target]) else resolve(gcwd, target)
                    k += 2
                    continue
                k += 2 if rest[k] == "-c" else 1
            if k < len(rest):
                yield gcwd, "git", rest[k], rest[k + 1:]
        elif prog == "svn" and rest:
            yield cwd, "svn", rest[0], rest[1:]


def run(args: list[str], cwd: str, timeout: int = 15) -> tuple[int, str]:
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout.decode("utf-8", errors="replace")
    except Exception as e:  # noqa: BLE001 — 실행 못 함(프로그램 없음 · 시간 초과 · 폴더 없음)
        return -1, str(e)


def git_root(cwd: str) -> str | None:
    rc, out = run(["git", "-C", cwd, "rev-parse", "--show-toplevel"], cwd)
    return out.strip() if rc == 0 and out.strip() else None


def porcelain(cwd: str, paths: list[str], untracked: str = "no") -> list[tuple[str, str]] | None:
    """git status 의 (XY, 저장소 기준 경로) 목록. 못 읽으면 None."""
    rc, out = run(["git", "-c", "core.quotepath=off", "-C", cwd, "status", "--porcelain=v1",
                   f"--untracked-files={untracked}", "--", *paths], cwd)
    if rc != 0:
        return None
    rows = []
    for line in out.splitlines():
        if len(line) > 3:
            path = line[3:].split(" -> ")[-1].strip().strip('"')
            rows.append((line[:2], path))
    return rows


def describe(root: str, rel: str) -> str:
    p = Path(root) / rel
    try:
        st = p.stat()
        when = datetime.fromtimestamp(st.st_mtime).strftime("%m-%d %H:%M")
        size = f"{st.st_size:,}B" if st.st_size < 1024 else f"{st.st_size / 1024:,.0f}KB"
        return f"{rel}  ({when} 수정 · {size})"
    except OSError:
        return f"{rel}  (파일 없음 · 지움 표시)"


def has_dynamic(paths: list[str]) -> bool:
    """변수 · 명령 치환이 든 경로 — 실행 전에는 값을 모른다. 와일드카드는 git 이 pathspec 으로 풀어 주므로 뺀다."""
    return any(("$" in p) or ("`" in p) for p in paths)


def flag_set(args: list[str]) -> set[str]:
    """긴 옵션은 그대로, 묶은 짧은 옵션(-fdx)은 낱자로 편다."""
    out = set()
    for a in args:
        if a.startswith("--"):
            out.add(a.split("=", 1)[0])
        elif a.startswith("-") and len(a) > 1:
            out.update(f"-{c}" for c in a[1:])
    return out


def guard_off(name: str) -> bool:
    return name in {x.strip() for x in os.environ.get("HARNESS_GUARD_ASK_OFF", "").split(",")}


def unattended() -> bool:
    return os.environ.get("HARNESS_UNATTENDED", "") == "1"


def decide(decision: str, reason: str) -> None:
    sys.stdout.write(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": decision,
        "permissionDecisionReason": reason}}, ensure_ascii=False))


def setup_stdout() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
