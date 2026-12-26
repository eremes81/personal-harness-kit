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
    value = sc.get("worker", a.get("score", 0)) if isinstance(sc, dict) else a.get("score", 0)
    try:
        return 0 if isinstance(value, bool) else float(value)
    except (TypeError, ValueError, OverflowError):
        return 0


def delivery_config(raw):
    """주입 훅과 같은 기준으로 숫자 문자열과 기본값을 처리한다."""
    cfg = {}
    for key, default in (("max_matches", 3), ("max_atom_body", 6000), ("max_total_chars", 9000)):
        try:
            value = int(raw.get(key, default)) if isinstance(raw, dict) else default
        except (TypeError, ValueError, OverflowError):
            value = default
        cfg[key] = value if value >= (0 if key == "max_total_chars" else 1) else default
    return cfg


def nested_repeat(pattern):
    """무제한 반복 안의 무제한 반복은 실패 시 탐색 시간이 폭증할 수 있다."""
    # 독립 실행하는 훅과 점검기에 같은 검사를 둔다.
    stack = [False]
    for token in re.findall(r"\\.|\[(?:\\.|[^\]\\])*\]|\)\s*(?:[+*]|\{\d*,\})|[()+*]|\{\d*,\}", pattern):
        if token == "(":
            stack.append(False)
        elif token.startswith(")") and len(stack) > 1:
            inner = stack.pop()
            repeated = len(token) > 1
            if inner and repeated:
                return True
            stack[-1] |= inner or repeated
        elif token[0] in "+*{":
            stack[-1] = True
    return False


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
                if nested_repeat(value):
                    result.append((atom.get("name"), f"{key}: 중첩된 무제한 반복"))
            except (re.error, TypeError) as e:
                result.append((atom.get("name"), f"{key}: {e}"))
    return result


CLIENT_CONTEXT_CAP = 10000   # Claude Code: 훅 하나가 넣는 문맥이 이 길이를 넘으면 파일로 빼고 앞 2,000자만 보여 준다
BLOCK_OVERHEAD = 90          # 주입 블록의 머리줄 · 꼬리줄


def top_level_alternatives(rx: str) -> list:
    """정규식을 가장 바깥의 | 로 나눈다. 괄호 · 대괄호 안과 \\| 는 건드리지 않는다."""
    parts, cur, depth, in_class, i = [], [], 0, False, 0
    while i < len(rx):
        ch = rx[i]
        if ch == "\\" and i + 1 < len(rx):
            cur.append(rx[i:i + 2]); i += 2; continue
        if in_class:
            in_class = ch != "]"
        elif ch == "[":
            in_class = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch == "|" and depth == 0:
            parts.append("".join(cur)); cur = []; i += 1; continue
        cur.append(ch); i += 1
    parts.append("".join(cur))
    return parts


def check_delivery(atoms: list, cfg: dict) -> int:
    """8. 한 번에 나가는 양 — 고른 atom 이 실제로 AI 에게 닿는가.
    주입 훅(inject_memory.py)은 max_total_chars(없으면 9000) 안에서만 싣는다. 넘치면 atom 마다 앞부분을 먼저 주고 점수 순으로 채운다.
    이 상한을 끄거나(0) 10,000자보다 크게 잡으면 Claude Code 가 출력 전체를 앞 2,000자 미리보기로 바꾼다."""
    cap = cfg["max_atom_body"]
    mx = cfg["max_matches"]
    total = cfg["max_total_chars"]
    sizes = []
    for a in atoms:
        f = _atom_path(a.get("path", ""))
        if f.exists() and wscore(a) > 0:
            sizes.append((min(len(f.read_text(encoding="utf-8-sig", errors="ignore")), cap) + BLOCK_OVERHEAD, a.get("name")))
    sizes.sort(reverse=True)
    worst = sum(n for n, _ in sizes[:mx])
    shown = "끔" if not total else f"{total}자"
    print(f"8. 한 번에 나가는 양  가장 큰 {mx}개가 함께 걸리면 {worst}자 · 합계 상한 {shown} · 도구 상한 {CLIENT_CONTEXT_CAP}자(Claude Code)")
    problems = 0
    if (not total or total > CLIENT_CONTEXT_CAP) and worst > CLIENT_CONTEXT_CAP:
        problems += 1
        print(f"   X 합계 상한이 {'꺼져 있어' if not total else '도구 상한보다 커서'} 한 번에 {worst}자까지 나간다 — "
              "Claude Code 에서는 앞 2,000자만 전달되고 나머지 atom 은 사라진다. config.max_total_chars 를 9000 이하로")
    elif total and worst > total:
        big = ", ".join(f"{name}({n}자)" for n, name in sizes[:3])
        print(f"   - 함께 걸리면 상한을 넘는다. 그때는 점수 낮은 atom 부터 앞부분만 나간다(중요한 내용은 atom 앞쪽에). 큰 것부터: {big}")
    for n, name in sizes:
        if total and n > total:
            problems += 1
            print(f"   X {name}: 혼자서도 합계 상한({total}자)을 넘는다 — 본문이 한 번도 실리지 않는다. max_atom_body 를 줄이거나 atom 을 나눌 것")
    return problems


def check_short_alternatives(atoms: list) -> None:
    """9. 낱말 속에 걸리는 짧은 조건(권고) — 영문·숫자 3자 이하인 갈래는 다른 낱말 속에서도 걸린다(lc → calc)."""
    found = []
    for a in atoms:
        for alt in top_level_alternatives(str(a.get("regex", ""))):
            if re.fullmatch(r"[A-Za-z0-9]{1,3}", alt):
                found.append((a.get("name"), alt))
    print(f"9. 짧은 조건       영문·숫자 3자 이하 갈래 {len(found)}건" + ("  (권고 사항)" if found else ""))
    for name, alt in found:
        print(f"   ⚠  {name}: '{alt}' — 다른 낱말 속에서도 걸린다. (?<![A-Za-z0-9]){alt}(?![A-Za-z0-9]) 처럼 앞뒤를 막을 것")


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
    m = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))   # 메모장이 붙이는 BOM 이 있어도 읽는다
    atoms = m.get("atoms", [])
    cfg = delivery_config(m.get("config"))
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
    cap = cfg["max_atom_body"]
    over = []
    for a in atoms:
        f = _atom_path(a.get("path", ""))
        if not f.exists():
            continue
        n = len(f.read_text(encoding="utf-8", errors="ignore"))
        if n > cap:
            over.append((a.get("name"), n, n - cap))
    print(f"5. 절단(본문 상한 {cap}자)  넘는 atom {len(over)}건  — prepend 방식이면 최신분은 살아 있다")
    for name, n, cut in sorted(over, key=lambda x: -x[2]):
        # append 방식이라도 "앞부분(주입 구간)에 절단 경고"가 있으면 통과 — 읽는 쪽이 알 수 있다
        noticed = False
        for a in atoms:
            if a.get("name") == name:
                f = _atom_path(a.get("path", ""))
                noticed = "JIT-TRUNCATION-NOTICE" in f.read_text(encoding="utf-8", errors="ignore")[:cap]
        bad = not noticed
        mark = "X" if bad else "-"
        if bad:
            problems += 1
        print(f"   {mark} {name}: {n}자 → 뒤 {cut}자({cut/n:.0%}) 미주입"
              + ("   ← 잘린 부분을 확인하고 본문 앞에 JIT-TRUNCATION-NOTICE 를 적거나 나눌 것" if bad else ""))

    # 6. 크라우딩 — 상위 max_matches 안에 상시 규칙이 드는가
    mx = cfg["max_matches"]
    top =[a.get("name") for a in sorted(atoms, key=wscore, reverse=True)[:mx]]
    always = [n for n in ("collab_rules", "user_preferences") if n in top]
    print(f"6. 크라우딩(top {mx})   상시 규칙 진입 {len(always)}/2  {top}")
    if any(a.get("name") == "collab_rules" for a in atoms) and "collab_rules" not in top:
        problems += 1
        print("   X collab_rules 가 상위권 밖 — 점수를 올리거나 max_matches 를 늘릴 것")

    # 4. MEMORY.md 색인에 링크가 있는가 (한 줄 포인터 규칙)
    index = (MEM / "MEMORY.md").read_text(encoding="utf-8") if (MEM / "MEMORY.md").exists() else ""
    unlinked = sorted(f.stem for f in files if f.name not in index)
    print(f"4. MEMORY.md 색인  색인에 없는 atom {len(unlinked)}건" + ("  (권고 사항)" if unlinked else ""))
    for name in unlinked:
        print(f"   ⚠  {name}")

    problems += check_delivery(atoms, cfg)
    check_short_alternatives(atoms)

    team = fm.team_dir()
    if team is not None:
        problems += _check_team(team, atoms, mx)

    print(f"\n결과: 문제 {problems}건" + ("" if problems else "  — JIT 주입 정상"))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
