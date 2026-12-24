#!/usr/bin/env python3
# ============================================================================
#  jit_check.py — JIT 메모리 주입이 실제로 덮고 있는지 검사한다.
# ----------------------------------------------------------------------------
#  왜: 새 atom 을 만들고 주입 목록(_jit_manifest.json) 갱신을 잊으면 그 atom 은 영영
#      주입되지 않는데, 아무도 알려주지 않는다. 목록은 tools/build_manifest.py 가 만든다.
#      2026-09-12 실측: atom 42건 중 5건 미등록 — 그 안에 user_preferences
#      (실행 우선·확인 질문 최소화)가 있었다. 규칙이 있는데 안 읽히고 있었다.
#
#  쓰는 법:  python tools/jit_check.py   (전역 설치면 tools/ 폴더째 두고 python ~/.claude/tools/jit_check.py —
#            같은 폴더의 frontmatter.py 를 쓴다)
#  팀 메모리(team_memory/, SCHEMA.md §8)가 있으면 팀 주입 목록도 본다(7번).
#  종료코드: 문제 있으면 1
#  표준 라이브러리만 사용.
# ============================================================================
from __future__ import annotations
import json, os, re, sys
import sys as _s; _s.stdout.reconfigure(encoding='utf-8')
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as fm  # noqa: E402  build_manifest.py 와 같은 머리말 해석기(줄 끝 주석 · 따옴표 처리)

CLAUDE = Path(__file__).resolve().parents[1]
PROJECT_KEY = os.environ.get("CLAUDE_MEMORY_PROJECT_KEY", "<프로젝트 키>")  # ~/.claude/projects/ 아래 메모리 폴더 이름


def _memory_dir():
    """메모리 폴더 찾기 — ① 환경변수 HARNESS_MEMORY_DIR ② 이 키트 안의 memory/
    ③ 열린 폴더(CLAUDE_PROJECT_DIR · GEMINI_PROJECT_DIR · 현재 폴더)의 memory/
    ④ 전역 설치: ~/.claude/projects/<CLAUDE_MEMORY_PROJECT_KEY>/memory"""
    env = os.environ.get("HARNESS_MEMORY_DIR")
    if env:
        return Path(env).expanduser()
    bases = [Path(__file__).resolve().parents[1]]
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


MEM = _memory_dir()
MANIFEST = MEM / "_jit_manifest.json"


def _injectable(p):
    # 승격 대기(status: pending) atom 은 일부러 주입하지 않는다(retro 4절).
    # 판정은 주입 목록을 만드는 build_manifest.py 와 같은 해석기로 한다. 예전에는 줄을 날 글자로
    # 비교해서 `status: pending   # 주석`(SCHEMA.md 예시 꼴)을 놓치고 「주입되지 않는다」로 오탐했다.
    meta = fm.read(p) or {}
    return str(meta.get("status", "")).lower() != "pending"


def wscore(a):
    sc = a.get("scores") or {}
    return sc.get("worker", a.get("score", 0))


def bad_patterns(atoms):
    result = []
    for atom in atoms:
        for key in ("regex", "intent_regex", "exclude_regex"):
            if key != "regex" and key not in atom:
                continue
            value = atom.get(key, "")
            if key != "regex" and (not isinstance(value, str) or not value.strip()):
                result.append((atom.get("name"), f"{key}: 비어 있지 않은 정규식 필요"))
                continue
            try:
                re.compile(value, re.IGNORECASE)
            except (re.error, TypeError) as e:
                result.append((atom.get("name"), f"{key}: {e}"))
    return result


def _check_team(team: Path, personal_atoms: list, mx: int) -> int:
    """7. 팀 주입 목록(SCHEMA.md §8) — 경로 실존 · 빠진 팀 atom · 정규식 · 개인과 합친 크라우딩."""
    files = {p.resolve() for p in fm.team_atom_files(team) if _injectable(p)}
    tm = team / "_jit_manifest.json"
    if not tm.exists():
        print(f"7. 팀 주입 목록    없음 · 팀 atom {len(files)}건  ({tm})")
        if files:
            print("   ❌ 팀 atom 이 하나도 주입되지 않는다 — python tools/build_manifest.py")
        return 1 if files else 0
    tatoms = json.loads(tm.read_text(encoding="utf-8")).get("atoms", [])
    broken = [(a.get("name"), a.get("path")) for a in tatoms if not (team / a.get("path", "")).exists()]
    covered = {(team / a.get("path", "")).resolve() for a in tatoms}
    missing = sorted(f.stem for f in files - covered)
    bad_rx = bad_patterns(tatoms)
    print(f"7. 팀 주입 목록    목록 {len(tatoms)}건 · 깨진 경로 {len(broken)}건 · 빠진 팀 atom {len(missing)}건 · "
          f"깨진 정규식 {len(bad_rx)}건  ({team})")
    problems = len(broken) + len(missing) + len(bad_rx)
    for n, p in broken:
        print(f"   ❌ {n} -> {p}")
    for n in missing:
        print(f"   ❌ {n}  ← 이 팀 atom 은 절대 주입되지 않는다")
    for n, e in bad_rx:
        print(f"   ❌ {n}: {e}")
    # 개인 · 팀을 합쳐도 상시 규칙이 주입 자리 안에 드는가(팀 atom 점수를 너무 높이면 밀려난다)
    top = [a.get("name") for a in sorted(personal_atoms + tatoms, key=wscore, reverse=True)[:mx]]
    print(f"   크라우딩(개인 + 팀 top {mx})  {top}")
    if any(a.get("name") == "collab_rules" for a in personal_atoms) and "collab_rules" not in top:
        problems += 1
        print("   X 팀 atom 때문에 collab_rules 가 상위권 밖 — 팀 atom 점수를 낮출 것(SCHEMA.md §8)")
    return problems


def main() -> int:
    if not MANIFEST.exists():
        print(f"[!] manifest 없음: {MANIFEST}")
        return 2
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    atoms = m.get("atoms", [])
    problems = 0

    # 1. 등록된 경로가 실제로 있는가
    broken = [(a.get("name"), a.get("path")) for a in atoms if not _atom_path(a.get("path", "")).exists()]
    print(f"1. 경로 실존       manifest {len(atoms)}건 · 깨진 경로 {len(broken)}건")
    for n, p in broken:
        problems += 1
        print(f"   ❌ {n} -> {p}")

    # 2. 파일은 있는데 등록이 안 된 atom
    covered = {_atom_path(a.get("path", "")).resolve() for a in atoms}
    files = {p.resolve() for p in MEM.glob("*.md") if p.name != "MEMORY.md" and _injectable(p)}
    missing = sorted(f.stem for f in files - covered)
    print(f"2. 미등록 atom     atom 파일 {len(files)}건 · 주입 대상에서 빠짐 {len(missing)}건")
    for name in missing:
        problems += 1
        print(f"   ❌ {name}  ← 이 atom 은 절대 주입되지 않는다")

    # 3. regex 가 컴파일되는가 (깨지면 그 atom 만 조용히 죽는다)
    bad_rx = bad_patterns(atoms)
    print(f"3. regex 문법      깨진 정규식 {len(bad_rx)}건")
    for n, e in bad_rx:
        problems += 1
        print(f"   ❌ {n}: {e}")

    # 5. 절단 경고 — 본문이 상한을 넘으면 그 초과분은 영영 주입되지 않는다
    cap = m.get("config", {}).get("max_atom_body", 6000)
    over = []
    for a in atoms:
        f = _atom_path(a.get("path", ""))
        if not f.exists():
            continue
        n = len(f.read_text(encoding="utf-8", errors="ignore"))
        if n > cap:
            over.append((a.get("name"), n, n - cap))
    # ⚠ 절단 자체는 결함이 아니다 — 새 내용을 "앞에" 쓰는 atom 은 최신분이 살아남는다.
    #   문제가 되는 건 append 방식(새 내용이 뒤로 쌓이는) atom 이다. 그건 최신 규칙이 통째로 죽는다.
    APPEND_STYLE = {"feedback"}          # 실측으로 확인된 append 방식 atom
    print(f"5. 절단(본문 상한 {cap}자)  넘는 atom {len(over)}건  — prepend 방식이면 최신분은 살아 있다")
    for name, n, cut in sorted(over, key=lambda x: -x[2]):
        # append 방식이라도 "앞부분(주입 구간)에 절단 경고"가 있으면 통과 — 읽는 쪽이 알 수 있다
        noticed = False
        for a in atoms:
            if a.get("name") == name:
                f = _atom_path(a.get("path", ""))
                noticed = "JIT-TRUNCATION-NOTICE" in f.read_text(encoding="utf-8", errors="ignore")[:cap]
        bad = name in APPEND_STYLE and not noticed
        mark = "X" if bad else "-"
        if bad:
            problems += 1
        print(f"   {mark} {name}: {n}자 → 뒤 {cut}자({cut/n:.0%}) 미주입"
              + ("   ← append 방식이라 **최신 규칙이 죽는다**" if name in APPEND_STYLE else ""))

    # 6. 크라우딩 — 상위 max_matches 안에 상시 규칙이 드는가
    mx = m.get("config", {}).get("max_matches", 3)
    top =[a.get("name") for a in sorted(atoms, key=wscore, reverse=True)[:mx]]
    always = [n for n in ("collab_rules", "user_preferences") if n in top]
    print(f"6. 크라우딩(top {mx})   상시 규칙 진입 {len(always)}/2  {top}")
    if "collab_rules" not in top:
        problems += 1
        print("   X collab_rules 가 상위권 밖 — 점수를 올리거나 max_matches 를 늘릴 것")

    # 4. MEMORY.md 색인에 링크가 있는가 (한 줄 포인터 규칙)
    index = (MEM / "MEMORY.md").read_text(encoding="utf-8") if (MEM / "MEMORY.md").exists() else ""
    unlinked = sorted(f.stem for f in files if f.name not in index)
    print(f"4. MEMORY.md 색인  색인에 없는 atom {len(unlinked)}건" + ("  (권고 사항)" if unlinked else ""))
    for name in unlinked:
        print(f"   ⚠  {name}")

    team = fm.team_dir()
    if team is not None:
        problems += _check_team(team, atoms, mx)

    print(f"\n결과: 문제 {problems}건" + ("" if problems else "  — JIT 주입 정상"))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
