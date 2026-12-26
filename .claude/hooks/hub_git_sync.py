"""개인정보 허브 git 동기화 훅 — 집 PC 전용(유일한 쓰기 주체).
정본 = <비공개 메모리 저장소>(origin 원격, 표시명 = 환경변수 HUB_LABEL) (2026-09-27 저자 지시 「차라리 비공개 git」).
v2 (2026-09-28, 구조 검토 반영):
- 쓰는 곳이 집 하나이므로 pull/rebase 를 하지 않는다 → 「충돌 한 번이면 영구 정지」 부류 제거.
  fetch 후 원격에 모르는 커밋이 있으면 push 하지 않고 경보(쓰는 곳이 하나인데 원격이 앞서 있다 = 이상 신호).
- push 반환코드 확인, 결과를 .git/hub_state.json 에 기록.
- 경보는 stderr 가 아니라 SessionStart stdout 한 줄(exit 0 훅의 stderr 는 debug 로그로만 가서 아무도 못 본다).
- 동시 세션 잠금(10분 지나면 무효) · 5분 넘은 index.lock / 중단된 rebase 잔존물 자가 정리.
- 인증 프롬프트 차단(GIT_TERMINAL_PROMPT=0 · GCM_INTERACTIVE=never), git 1회 20초.
실패해도 세션은 막지 않는다(항상 exit 0)."""
import os, re, subprocess, sys, datetime, json, time
from pathlib import Path
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
PROJECT_KEY = os.environ.get("CLAUDE_MEMORY_PROJECT_KEY", "<프로젝트 키>")  # ~/.claude/projects/ 아래 메모리 폴더 이름
HUB_LABEL = os.environ.get("HUB_LABEL", "<비공개 메모리 저장소>")  # 세션 첫 줄에 보일 저장소 표시명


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


def _emit(text):
    """SessionStart 알림 — 네 도구 공통 규약(stdout JSON 의 hookSpecificOutput.additionalContext)."""
    sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                         "additionalContext": text}}, ensure_ascii=False))


REPO = os.environ.get("HUB_REPO") or str(_memory_dir())
GITDIR = os.path.join(REPO, ".git")
LOCK = os.path.join(GITDIR, "hub_sync.lock")
STATE = os.path.join(GITDIR, "hub_state.json")
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")

def git(*a, timeout=20):
    cmd = ["git", "-C", REPO, "-c", "core.quotepath=false", *a]
    options = dict(text=True, encoding="utf-8", errors="replace", env=ENV)
    if os.name != "nt":
        return subprocess.run(cmd, capture_output=True, timeout=timeout, **options)
    # Windows 의 run(timeout)은 git 만 종료하고 자식이 물려받은 파이프가 닫히기를 기다린다.
    # 작업 개체에 묶어 시간 초과 때 자식까지 종료한다. 출력 회수도 무기한 기다리지 않는다.
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    job = kernel.CreateJobObjectW(None, None)
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **options)
        assigned = job and kernel.AssignProcessToJobObject(job, int(proc._handle))
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            if assigned:
                kernel.TerminateJobObject(job, 1)
            proc.kill()
            proc.wait(timeout=1)
            raise
        return subprocess.CompletedProcess(cmd, proc.returncode, out, err)
    finally:
        if job:
            kernel.CloseHandle(job)

def session_tag():
    """훅 이벤트는 한 번만 읽고, session_id 이외의 내용은 기록하지 않는다."""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return ""
        event = json.load(getattr(sys.stdin, "buffer", sys.stdin))
        sid = event.get("session_id") if isinstance(event, dict) else None
        if isinstance(sid, str) and re.fullmatch(r"[A-Za-z0-9_-]+", sid):
            return f" s:{sid[:8]}"
    except (ValueError, OSError):
        pass
    return ""

def now():
    return datetime.datetime.now().strftime("%m-%d %H:%M")

def load_state():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {}

def save_state(s):
    try:
        json.dump(s, open(STATE, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception:
        pass

def acquire():
    try:
        if os.path.exists(LOCK) and time.time() - os.path.getmtime(LOCK) > 600:
            os.remove(LOCK)
        # Windows 는 프로세스가 강제로 끝나도 마지막 핸들이 닫힐 때 잠금을 지운다.
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_TEMPORARY", 0))
        try:
            os.write(fd, str(os.getpid()).encode())
        except OSError:
            os.close(fd)
            raise
        return fd
    except FileExistsError:
        return None
    except PermissionError:
        if os.name != "nt" or not os.path.exists(LOCK):
            raise
        return None

def self_heal():
    fixed = []
    il = os.path.join(GITDIR, "index.lock")
    if os.path.exists(il) and time.time() - os.path.getmtime(il) > 300:
        os.remove(il); fixed.append("index.lock 제거")
    if os.path.isdir(os.path.join(GITDIR, "rebase-merge")) or os.path.isdir(os.path.join(GITDIR, "rebase-apply")):
        git("rebase", "--abort"); fixed.append("중단된 rebase 정리")
    return fixed

def sensitive_name(path):
    name = path.rsplit("/", 1)[-1].casefold()
    if name.endswith(".pub") or name in (".env.example", ".env.sample", ".env.template"):
        return False
    return (name == ".env" or name.startswith(".env.") or name.endswith(".pem")
            or name in ("id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials.json", "secrets.json")
            or re.search(r"(?:^|[._-])tokens?\.txt$", name) is not None)


def sensitive_paths(result):
    """내용과 파일 이름은 출력하지 않는다. 목록 확인 실패 때도 자동 백업을 멈춘다."""
    return result.returncode or any(
        sensitive_name(name)
        for name in result.stdout.split("\0")
    )


def commit_and_push(mode, tag, state):
    """(사용자에게 보일 결과, 원격 main 갱신 여부). git stderr/파일명은 상태에 남기지 않는다."""
    warning = "⚠ 민감 파일 또는 목록 확인 실패 — 자동 백업 중단. 민감 파일은 .gitignore에 넣고, 이미 추적 중이면 추적에서 빼세요. 미전송 이력도 확인하세요"
    files = git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if sensitive_paths(files):
        return warning, False
    # 첫 커밋이 없는 중첩 저장소에는 상위에 기록할 커밋 번호도 없다.
    skipped = []
    for name in files.stdout.split("\0"):
        if name.endswith("/") and (Path(REPO) / name / ".git").exists():
            head = git("-C", name, "rev-parse", "--verify", "--quiet", "HEAD")
            if head.returncode:
                skipped.append(":(exclude,literal)" + name.rstrip("/"))
    paths = ["--", ".", *skipped] if skipped else []
    if git("add", "-A", *paths).returncode:
        return "⚠ add 실패 — 변경을 백업하지 않음", False
    index = git("ls-files", "--stage", "-z")
    if index.returncode:
        return "⚠ 중첩 저장소 확인 실패 — push 중단", False
    state["nested_count"] = len(skipped) + sum(row.startswith("160000 ") for row in index.stdout.split("\0"))
    staged = git("diff", "--cached", "--quiet", "--ignore-submodules=none", "--")
    if staged.returncode == 1:
        c = git("commit", "-q", "-m", f"auto[{mode}]: {datetime.datetime.now():%Y-%m-%d %H:%M} 집PC{tag}")
        if c.returncode:
            return "⚠ commit 실패 — 변경을 백업하지 않음", False
    elif staged.returncode:
        return "⚠ 스테이징 확인 실패 — push 중단", False
    # git add 뒤 변경되었거나 커밋 훅이 새 파일을 만든 경우도 성공으로 세지 않는다.
    status = git("status", "--porcelain", "--untracked-files=normal", "--ignore-submodules=all", *paths)
    if status.returncode or status.stdout:
        return "⚠ 작업 트리가 깨끗하지 않거나 확인 실패 — push 중단", False
    if git("fetch", "-q", "origin").returncode:
        return "⚠ fetch 실패 — 원격 백업을 확인하지 못함", False
    remote = git("show-ref", "--verify", "--quiet", "refs/remotes/origin/main")
    if remote.returncode == 0:
        unknown = git("rev-list", "--count", "HEAD..refs/remotes/origin/main")
        count = unknown.stdout.strip()
        if unknown.returncode or not count.isdecimal():
            return "⚠ 원격 커밋 확인 실패 — push 중단", False
        if count != "0":
            return f"⚠ 원격에 모르는 커밋 {count}건 — push 중단", False
    elif remote.returncode != 1:
        return "⚠ 원격 main 확인 실패 — push 중단", False
    # 새 원격도 허용한다. 일반 push라 fetch 이후 상대가 먼저 올린 경우 덮어쓰지 않는다.
    target = "refs/heads/main"
    # 앞서 만든 커밋에서 추가했다가 지운 파일도 원격에는 전송된다.
    outgoing = "refs/remotes/origin/main..HEAD" if remote.returncode == 0 else "HEAD"
    if sensitive_paths(git("log", "--format=", "--name-only", "-z", "--no-renames", "-m", outgoing, "--")):
        return warning, False
    pushed = git("push", "--porcelain", "origin", "HEAD:" + target, timeout=30)
    if pushed.returncode:
        return "⚠ push 실패 — 원격 백업을 확인하지 못함", False
    # --porcelain: <flag> TAB <from>:<to> TAB <summary>. '='는 실제 전송이 아니다.
    for line in pushed.stdout.splitlines():
        fields = line.split("\t")
        if len(fields) >= 3 and fields[1].endswith(":" + target):
            if fields[0] == "=":
                return "변경 없음 — 원격과 동일", False
            if fields[0] in (" ", "*"):
                return "push 성공", True
    return "⚠ push 결과 확인 실패 — 성공 시각을 갱신하지 않음", False


def sync(mode, tag=""):
    lock = acquire()
    if lock is None:
        return load_state(), "다른 세션이 동기화 중 — 이번 회차 건너뜀"
    try:
        st = load_state()
        notes = []
        try:
            notes = self_heal()
            st.pop("nested_count", None)
            msg, pushed = commit_and_push(mode, tag, st)
            if pushed:
                st["last_push_ok"] = now()
        except (OSError, subprocess.TimeoutExpired):
            msg = "⚠ git 실행 실패 또는 시간 초과 — 원격 백업을 확인하지 못함"
        ahead = "?"
        try:
            count = git("rev-list", "--count", "refs/remotes/origin/main..HEAD")
            if count.returncode == 0 and count.stdout.strip().isdecimal():
                ahead = count.stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            pass
        if notes:
            msg += " · 자가정리: " + ", ".join(notes)
        st.update({"last_run": now(), "last_mode": mode, "last_result": msg, "unpushed": ahead})
        save_state(st)
        return st, msg
    finally:
        os.close(lock)
        if os.name != "nt":
            try:
                os.remove(LOCK)
            except OSError:
                pass

def main(mode):
    global GITDIR, LOCK, STATE
    if os.path.isfile(GITDIR):
        result = git("rev-parse", "--absolute-git-dir")
        if not result.returncode and result.stdout.strip():
            GITDIR = result.stdout.rstrip("\r\n")
            LOCK = os.path.join(GITDIR, "hub_sync.lock")
            STATE = os.path.join(GITDIR, "hub_state.json")
    if not os.path.isdir(GITDIR):
        if mode == "start":
            _emit("[허브] ⚠ 메모리 폴더가 git 저장소가 아님 — 허브 동기화 꺼짐")
        return
    prev = load_state()
    st, msg = sync(mode, session_tag())
    if mode == "start":
        last = prev.get("last_result", "기록 없음")
        nested = st.get("nested_count", 0)
        if nested:
            msg += f" · 중첩 저장소 {nested}개 내부 파일 제외(상위에는 커밋 번호만 기록)"
        _emit(f"[허브 {HUB_LABEL}] 지난 회차({prev.get('last_run','?')} {prev.get('last_mode','?')}): {last} · "
              f"이번 시작: {msg} · 미전송 커밋 {st.get('unpushed','?')} · 마지막 push 성공 {st.get('last_push_ok','없음')}"
              + (" — ⚠가 있으면 첫 응답에서 저자에게 한 줄로 알릴 것" if "⚠" in (msg + last) else ""))

if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) > 1 else "end")
    except Exception:
        if (sys.argv[1:2] or [""])[0] == "start":
            _emit("[허브] ⚠ 동기화 결과를 확인하지 못함")
