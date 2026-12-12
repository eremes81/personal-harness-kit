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
import os, subprocess, sys, datetime, json, time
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


def _emit(text):
    """SessionStart 알림 — 네 도구 공통 규약(stdout JSON 의 hookSpecificOutput.additionalContext)."""
    sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                         "additionalContext": text}}, ensure_ascii=False))


try:  # 도구가 stdin 으로 넘긴 JSON 은 쓰지 않지만 파이프는 비워 둔다(막힘 방지)
    if not sys.stdin.isatty():
        sys.stdin.buffer.read()
except Exception:
    pass

REPO = os.environ.get("HUB_REPO") or str(_memory_dir())
GITDIR = os.path.join(REPO, ".git")
LOCK = os.path.join(GITDIR, "hub_sync.lock")
STATE = os.path.join(GITDIR, "hub_state.json")
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")

def git(*a, timeout=20):
    return subprocess.run(["git", "-C", REPO, "-c", "core.quotepath=false", *a], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, env=ENV)

def session_tag():
    """훅 stdin JSON 의 session_id 앞 8자리(어느 세션이 만든 변경인지 커밋에 남긴다). 수동 실행이면 빈 문자열."""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return ""
        import threading
        box = []
        t = threading.Thread(target=lambda: box.append(sys.stdin.read()), daemon=True)
        t.start(); t.join(1.5)
        sid = json.loads(box[0]).get("session_id", "") if box and box[0].strip() else ""
        return f" s:{sid[:8]}" if sid else ""
    except Exception:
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
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode()); os.close(fd)
        return True
    except FileExistsError:
        return False

def self_heal():
    fixed = []
    il = os.path.join(GITDIR, "index.lock")
    if os.path.exists(il) and time.time() - os.path.getmtime(il) > 300:
        os.remove(il); fixed.append("index.lock 제거")
    if os.path.isdir(os.path.join(GITDIR, "rebase-merge")) or os.path.isdir(os.path.join(GITDIR, "rebase-apply")):
        git("rebase", "--abort"); fixed.append("중단된 rebase 정리")
    return fixed

def sync(mode, tag=""):
    st = load_state()
    if not acquire():
        return st, "다른 세션이 동기화 중 — 이번 회차 건너뜀"
    try:
        notes = self_heal()
        git("add", "-A")
        if git("status", "--porcelain").stdout.strip():
            git("commit", "-q", "-m", f"auto[{mode}]: {datetime.datetime.now():%Y-%m-%d %H:%M} 집PC{tag}")
        f = git("fetch", "-q", "origin")
        if f.returncode:
            msg = "⚠ fetch 실패(오프라인·인증?) — 로컬 커밋만 남김"
        else:
            unknown = git("rev-list", "--count", "HEAD..origin/main").stdout.strip() or "0"
            if unknown != "0":
                msg = f"⚠ 원격에 집이 모르는 커밋 {unknown}건 — push 중단(쓰는 곳은 집 하나뿐이어야 함, 확인 필요)"
            else:
                p = git("push", "-q", "origin", "HEAD:main", timeout=30)
                last_err = ((p.stderr or '').strip().splitlines() or ['?'])[-1]
                msg = "push 성공" if p.returncode == 0 else f"⚠ push 실패: {last_err}"
                if p.returncode == 0:
                    st["last_push_ok"] = now()
        ahead = git("rev-list", "--count", "origin/main..HEAD").stdout.strip() or "?"
        if notes:
            msg += " · 자가정리: " + ", ".join(notes)
        st.update({"last_run": now(), "last_mode": mode, "last_result": msg, "unpushed": ahead})
        save_state(st)
        return st, msg
    finally:
        try:
            os.remove(LOCK)
        except Exception:
            pass

def main(mode):
    if not os.path.isdir(GITDIR):
        if mode == "start":
            _emit("[허브] ⚠ 메모리 폴더가 git 저장소가 아님 — 허브 동기화 꺼짐")
        return
    prev = load_state()
    st, msg = sync(mode, session_tag())
    if mode == "start":
        last = prev.get("last_result", "기록 없음")
        _emit(f"[허브 {HUB_LABEL}] 지난 회차({prev.get('last_run','?')} {prev.get('last_mode','?')}): {last} · "
              f"이번 시작: {msg} · 미전송 {st.get('unpushed','?')} · 마지막 push 성공 {st.get('last_push_ok','없음')}"
              + (" — ⚠가 있으면 첫 응답에서 저자에게 한 줄로 알릴 것" if "⚠" in (msg + last) else ""))

if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) > 1 else "end")
    except Exception as e:
        if (sys.argv[1:2] or [""])[0] == "start":
            _emit(f"[허브] ⚠ 동기화 훅 예외: {e}")
