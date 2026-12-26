#!/usr/bin/env python3
"""revert_guard.py — PreToolUse(Bash · PowerShell): 되돌리면 사라지는 수정이 있을 때만 확인을 받는다.

왜
  `git restore` · `git checkout -- <파일>` · `git reset --hard` · `git clean -f` · `svn revert` 는 커밋하지 않은
  수정을 지운다. 지운 수정은 저장소 어디에도 없어서 되살릴 수 없다. 저자의 작업 사본에서 파일 하나를 되돌려
  작업이 사라진 일이 있었고, 여러 세션이 한 작업 사본을 함께 쓰면 남의 세션 수정을 되돌릴 위험이 늘 있다.
  키트는 규칙을 덧붙이지 않고 상향식으로 키우는 쪽이지만, 되돌릴 수 없는 동작은 예외로 막는다.

판정 (명령 안의 되돌리기마다)
  1) 대상에 커밋하지 않은 수정이 없다 → 통과(출력 없음). 지울 것이 없다
  2) 수정이 있다 → ask. 파일마다 상태 · 마지막 수정 시각 · 크기를 보여 준다(최대 15개)
  3) 대상을 풀지 못했다(변수 · 명령 치환 · --pathspec-from-file · svn --targets) 또는 상태를 못 읽었다 → ask
  4) 무인 실행(HARNESS_UNATTENDED=1) → ask 자리에서 deny. 확인할 사람이 없다
  5) HARNESS_GUARD_ASK_OFF 에 revert_guard 가 있으면 ask 자리에서 묻지 않고 통과(무인 deny 는 그대로)
  heredoc 본문과 따옴표 안의 글자(커밋 메시지 등)는 명령이 아니라 잡지 않는다.

잡는 명령
  git restore(--staged 만 있으면 색인만 바꾸므로 통과) · git checkout [<커밋>] -- <경로> · git checkout <있는 경로>
  git checkout -f · git switch -f/--discard-changes · git reset --hard · git clean -f(지울 목록은 git clean -n 으로)
  git stash drop · git stash clear(저장해 둔 수정 묶음이 사라진다) · svn revert
안 보는 것
  xargs 는 Bash 의 옵션 없는 xargs git … -- 경로 전달만 본다. 옵션·치환식·입력 스트림은 해석하지 않는다.
  변수로 조립한 명령, 따옴표 안의 명령 치환, 복잡한 중첩·이스케이프, 스크립트 파일 본문과 지원하지 않는 실행기 옵션은 풀지 않는다.
  python 같은 다른 프로그램 안에서 부르는 git, 별칭, rm -rf 같은 저장소 밖 삭제, git push --force(원격 쪽 손실).
  판정이 예외로 죽으면 stderr 에 한 줄 남기고 통과한다(막는 훅이 고장 나서 모든 명령을 막지 않게).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _shell as sh  # noqa: E402

NAME = "revert_guard"
MAX_SHOW = 15


def checkout_paths(gcwd: str | None, args: list[str]):
    """git checkout 이 작업 트리를 덮어쓰는 경로. None = 덮어쓰지 않음, [] = 저장소 전체."""
    if "--" in args:
        return args[args.index("--") + 1:] or None
    flags = sh.flag_set(args)
    plain = [a for a in args if not a.startswith("-")]
    if flags & {"-b", "-B", "--orphan"}:
        return [] if flags & {"-f", "--force"} else None
    paths = [a for a in plain if a == "." or gcwd is None or os.path.exists(sh.resolve(gcwd, a))]
    if paths:
        return paths
    return [] if flags & {"-f", "--force"} else None


def restore_paths(args: list[str]):
    flags = sh.flag_set(args)
    if flags & {"-S", "--staged"} and not flags & {"-W", "--worktree"}:
        return None
    if "--pathspec-from-file" in flags:
        return ["$pathspec-from-file"]
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
            continue
        if a in ("-s", "--source"):
            skip = True
            continue
        if a != "--" and not a.startswith("-"):
            out.append(a)
    return out or None


def judge_git(gcwd: str | None, sub: str, args: list[str]) -> tuple[str, list[str]] | None:
    """(무엇을, 지워질 목록) 또는 None(지울 것 없음). 목록이 ['?…'] 이면 풀지 못한 것."""
    flags = sh.flag_set(args)
    unknown_dir = ["?git -C 작업 폴더가 동적이라 변경 상태를 확인할 수 없습니다"]
    if sub == "stash" and args and args[0] in ("drop", "clear"):
        if gcwd is None:
            return f"git stash {args[0]}", unknown_dir
        rc, out = sh.run(["git", "-C", gcwd, "stash", "list"], gcwd)
        lines = out.strip().splitlines() if rc == 0 else []
        if args[0] == "drop":
            ref = next((a for a in args[1:] if not a.startswith("-")), "stash@{0}")
            lines = [l for l in lines if l.startswith(ref + ":")]
        return (f"git stash {args[0]}", lines) if lines else None
    if sub == "clean":
        if flags & {"-n", "--dry-run"} or not flags & {"-f", "--force"}:
            return None
        if gcwd is None:
            return "git clean", unknown_dir
        extra = [f for f in ("-d", "-x", "-X") if f in flags]
        paths = [a for a in args if a != "--" and not a.startswith("-")]
        if sh.has_dynamic(paths):
            return "git clean", ["?대상에 변수 · 와일드카드가 있어 지울 목록을 미리 못 뽑았습니다"]
        rc, out = sh.run(["git", "-c", "core.quotepath=off", "-C", gcwd, "clean", "-n", *extra, "--", *paths], gcwd)
        if rc != 0:
            return "git clean", ["?git clean -n 을 읽지 못했습니다"]
        files = [l.replace("Would remove ", "", 1) for l in out.splitlines() if l.startswith("Would remove ")]
        return ("git clean (추적하지 않는 파일 삭제)", files) if files else None
    if sub == "reset":
        paths = [] if "--hard" in flags else None
        what = "git reset --hard"
    elif sub == "checkout":
        paths, what = checkout_paths(gcwd, args), "git checkout"
    elif sub == "switch":
        paths = [] if flags & {"-f", "--force", "--discard-changes"} else None
        what = "git switch --discard-changes"
    elif sub == "restore":
        paths, what = restore_paths(args), "git restore"
    else:
        return None
    if paths is None:
        return None
    if gcwd is None:
        return what, unknown_dir
    if sh.has_dynamic(paths):
        return what, ["?대상에 변수 · 명령 치환이 있어 무엇이 지워질지 미리 못 봤습니다"]
    rows = sh.porcelain(gcwd, paths)
    if rows is None:
        return what, ["?git status 를 읽지 못했습니다(저장소 밖이거나 경로가 틀렸을 수 있습니다)"]
    root = sh.git_root(gcwd) or gcwd
    changed = [sh.describe(root, p) + f"  [{xy.strip()}]" for xy, p in rows if xy != "??"]
    return (what, changed) if changed else None


def judge_svn(cwd: str, sub: str, args: list[str]) -> tuple[str, list[str]] | None:
    if sub != "revert":
        return None
    if "--targets" in args:
        return "svn revert", ["?--targets 파일 안의 대상은 미리 보지 않았습니다"]
    paths = [a for a in args if not a.startswith("-")]
    if not paths or sh.has_dynamic(paths):
        return "svn revert", ["?되돌릴 대상을 풀지 못했습니다"]
    rc, out = sh.run(["svn", "status", "-q", *paths], cwd)
    if rc != 0:
        return "svn revert", ["?svn status 를 읽지 못했습니다"]
    changed = [l.strip() for l in out.splitlines() if l[:1] in "MADRC!" and l.strip()]
    return ("svn revert", changed) if changed else None


def main() -> int:
    sh.setup_stdout()
    payload = sh.read_payload()
    cmd, tool = sh.command_of(payload)
    if not cmd or not any(w in cmd for w in ("restore", "checkout", "reset", "clean", "switch", "stash", "revert")):
        return 0
    cwd = str(payload.get("cwd") or os.getcwd())
    found = []
    for gcwd, prog, sub, args in sh.calls(cmd, cwd, powershell=tool.lower() == "powershell"):
        hit = judge_git(gcwd, sub, args) if prog == "git" else judge_svn(gcwd, sub, args)
        if hit:
            found.append(hit)
    if not found:
        return 0
    lines = []
    for what, items in found:
        lines.append(f"■ {what}")
        for it in items[:MAX_SHOW]:
            lines.append("  - " + (it[1:] if it.startswith("?") else it))
        if len(items) > MAX_SHOW:
            lines.append(f"  … 외 {len(items) - MAX_SHOW}개")
    reason = ("[되돌리기 확인] 이 명령은 커밋하지 않은 수정을 지웁니다. 지운 수정은 되살릴 수 없습니다.\n"
              + "\n".join(lines)
              + "\n내가 만든 수정인지, 다른 세션 · 사람의 수정이 섞였는지 확인한 뒤 진행하세요.")
    if sh.unattended():
        sh.decide("deny", reason + "\n(무인 실행이라 확인할 사람이 없어 막았습니다.)")
    elif sh.guard_off(NAME):
        return 0
    else:
        sh.decide("ask", reason)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        sys.stderr.write(f"[{NAME}] 판정 중 오류로 건너뜀: {e}\n")
        sys.exit(0)
