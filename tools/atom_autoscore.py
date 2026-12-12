#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
atom_autoscore.py — atom 자동 가중치 엔진 (회고 → 점수)
================================================================================
회고(retro/)에 atom 이 얼마나 자주 · 최근에 다시 등장했는지로 _jit_manifest.json 의 score 를 다시 매긴다.
  - memory/*.md 평면 구조 + _jit_manifest.json (build_manifest.py 가 atom 머리말로 만든다)
  → 기존 regex/path/name/description 은 보존하고 score 만 회고 누적으로 자동 재계산.
  → atom 머리말에 keywords 가 있으면 매칭 패턴에 더한다(SCHEMA.md).
  → build_manifest.py 는 이미 등록된 atom 의 score 를 덮어쓰지 않으므로 둘을 같이 써도 된다.

score 공식:
  score = recent_refs*2          # 최근 30일 회고 언급 횟수
        + recurrence*5           # atom이 등장한 고유 회고 날짜 수
        + recency_bonus          # 마지막 언급 exp decay, 7일 half-life, max 10
        + manual_weight          # frontmatter 수동 가중치(없으면 0)
        + fast_track             # 14일 이내 신규 atom 보호 가산(+8, recurrence<3)
        - age_penalty            # 생성 180일 초과분 / 30 감쇠

동작:
  --apply 없으면 dry-run(리포트만, 파일 미변경).
  --apply 시 _jit_manifest.json의 각 atom score 갱신 + score 내림차순 정렬.

실행:
  python tools/atom_autoscore.py            # dry-run 리포트
  python tools/atom_autoscore.py --apply    # manifest score 실제 갱신
================================================================================
"""
from __future__ import annotations

import io
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

# Windows 콘솔 UTF-8 강제 (bash on Windows 인코딩 사고 회피)
if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

# --- 경로 (훅과 같은 순서로 메모리 폴더를 찾는다 — tools/frontmatter.py) ---
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as _fm  # noqa: E402
MEMORY_ROOT = _fm.memory_dir()                            # .../memory/
MANIFEST_PATH = MEMORY_ROOT / "_jit_manifest.json"
RETRO_DIR = MEMORY_ROOT / "retro"

# --- 파라미터 ---
RECENT_DAYS = 30
HALF_LIFE_DAYS = 7
AGE_THRESHOLD_DAYS = 180
RECENCY_BONUS_MAX = 10.0
FAST_TRACK_WINDOW_DAYS = 14
FAST_TRACK_BONUS = 8.0

# tier 임계(atom 수가 적을 때 기준 — 회고가 쌓이면 재조정)
TIER_0_THRESHOLD = 30     # Hot
TIER_1_THRESHOLD = 8      # Warm

RE_FM = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def parse_frontmatter(text: str) -> dict:
    """단순 YAML frontmatter 파서 (인라인 리스트·스칼라만)."""
    m = RE_FM.match(text)
    if not m:
        return {}
    result = {}
    for line in m.group(1).splitlines():
        line = line.rstrip()
        if not line or line.startswith("#"):
            continue
        mk = re.match(r"^(\w+)\s*:\s*(.*)$", line)
        if not mk:
            continue
        key, val = mk.group(1), mk.group(2).strip()
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            result[key] = [v.strip().strip('"').strip("'") for v in inner.split(",") if v.strip()] if inner else []
        elif val:
            result[key] = val.strip('"').strip("'")
    return result


def parse_date(s: str) -> date | None:
    if not s:
        return None
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def collect_retro_texts() -> list[tuple[Path, date | None, str]]:
    """retro/ 전체(daily/weekly/monthly) 텍스트 + 파일명 날짜 캐시."""
    out = []
    if not RETRO_DIR.is_dir():
        return out
    for p in sorted(RETRO_DIR.rglob("*.md")):
        if p.name.upper() == "README.MD":
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        out.append((p, extract_retro_date(p), text))
    return out


def extract_retro_date(p: Path) -> date | None:
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", p.stem)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except Exception:
            return None
    m2 = re.fullmatch(r"(\d{4})-(\d{2})", p.stem)        # 월간 통합 → 월 말일
    if m2:
        try:
            y, mo = int(m2.group(1)), int(m2.group(2))
            nm = date(y + 1, 1, 1) if mo == 12 else date(y, mo + 1, 1)
            return nm - timedelta(days=1)
        except Exception:
            return None
    # 주간 YYYY-Www → 해당 주 목요일 근사
    m3 = re.fullmatch(r"(\d{4})-W(\d{2})", p.stem)
    if m3:
        try:
            return date.fromisocalendar(int(m3.group(1)), int(m3.group(2)), 4)
        except Exception:
            return None
    return None


def extract_inner_dates(text: str) -> list[date]:
    """월간 통합 회고 본문의 '## YYYY-MM-DD' 섹션 일자 추출."""
    out = []
    for m in re.finditer(r"^##\s+(?:일일 회고:\s*)?(\d{4})-(\d{2})-(\d{2})\b", text, re.M):
        try:
            out.append(date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
        except Exception:
            continue
    return out


def build_patterns(name: str, regex: str | None, keywords: list[str]) -> list[re.Pattern]:
    """atom name + 기존 manifest regex + (있으면) keywords 로 매칭 패턴 구성."""
    pats: list[re.Pattern] = []
    # name 토큰 (snake_case → 단어 경계)
    try:
        pats.append(re.compile(r"\b" + re.escape(name) + r"\b", re.IGNORECASE))
    except re.error:
        pass
    # 기존 수동 regex(잘 튜닝됨) 그대로 활용
    if regex:
        try:
            pats.append(re.compile(regex, re.IGNORECASE))
        except re.error:
            pass
    # keywords(노이즈 제거: phrase or 한글3+ or 영문5+)
    for kw in keywords or []:
        kw = str(kw).strip()
        if not kw:
            continue
        ko = sum(1 for c in kw if "가" <= c <= "힣")
        en = sum(1 for c in kw if c.isascii() and c.isalpha())
        if not (" " in kw or ko >= 3 or en >= 5):
            continue
        try:
            pats.append(re.compile(re.escape(kw), re.IGNORECASE))
        except re.error:
            continue
    return pats


def find_hits(pats: list[re.Pattern], retro_texts) -> set[date]:
    """atom 이 등장한 고유 회고 날짜 집합."""
    hits: set[date] = set()
    for p, fdate, text in retro_texts:
        inner = extract_inner_dates(text)
        if inner:   # 월간 통합 → 섹션 단위
            for sec in re.split(r"^##\s+", text, flags=re.M)[1:]:
                m = re.match(r"(?:일일 회고:\s*)?(\d{4})-(\d{2})-(\d{2})\b", sec)
                if not m:
                    continue
                try:
                    sd = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                except Exception:
                    continue
                if any(pat.search(sec) for pat in pats):
                    hits.add(sd)
        else:
            if fdate and any(pat.search(text) for pat in pats):
                hits.add(fdate)
    return hits


def compute_score(fm: dict, hit_dates: set[date], today: date) -> dict:
    recent_cutoff = today - timedelta(days=RECENT_DAYS)
    recent_refs = sum(1 for d in hit_dates if d >= recent_cutoff)
    recurrence = len(hit_dates)

    last_ref = max(hit_dates) if hit_dates else parse_date(fm.get("last_updated") or fm.get("updated"))
    if last_ref:
        days_since = max(0, (today - last_ref).days)
        recency_bonus = RECENCY_BONUS_MAX * (0.5 ** (days_since / HALF_LIFE_DAYS))
    else:
        recency_bonus = 0.0

    try:
        manual = float(fm.get("manual_weight", 0) or 0)
    except Exception:
        manual = 0.0

    created = parse_date(fm.get("created"))
    age_penalty = 0.0
    if created:
        age_days = (today - created).days
        if age_days > AGE_THRESHOLD_DAYS:
            age_penalty = (age_days - AGE_THRESHOLD_DAYS) / 30.0

    fast_track = FAST_TRACK_BONUS if (created and (today - created).days <= FAST_TRACK_WINDOW_DAYS and recurrence < 3) else 0.0

    score = (recent_refs * 2) + (recurrence * 5) + recency_bonus + manual + fast_track - age_penalty
    tier = 0 if score >= TIER_0_THRESHOLD else (1 if score >= TIER_1_THRESHOLD else 2)
    return {
        "score": round(score, 2),
        "tier": tier,
        "breakdown": {
            "recent_refs": recent_refs, "recurrence": recurrence,
            "recency_bonus": round(recency_bonus, 2), "manual_weight": manual,
            "fast_track": round(fast_track, 2), "age_penalty": round(age_penalty, 2),
        },
    }


def main() -> int:
    apply = "--apply" in sys.argv
    today = date.today()

    if not MANIFEST_PATH.exists():
        print(f"[error] manifest 없음: {MANIFEST_PATH}", file=sys.stderr)
        return 1
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    atoms = manifest.get("atoms", [])
    retro_texts = collect_retro_texts()

    rows = []
    for atom in atoms:
        name = atom.get("name", "")
        rel = atom.get("path", "")
        # atom 본문 frontmatter (keywords · manual_weight · created — 있으면 활용)
        fm = {}
        kws = []
        atom_file = None
        if rel:  # 메모리 폴더 기준 → 파일 이름만 → ~/.claude 기준(전역 설치 manifest)
            for cand in (MEMORY_ROOT / rel, MEMORY_ROOT / Path(rel).name, Path.home() / ".claude" / rel):
                if cand.exists():
                    atom_file = cand
                    break
        if atom_file and atom_file.exists():
            ft = atom_file.read_text(encoding="utf-8", errors="replace")
            fm = parse_frontmatter(ft)
            kws = fm.get("keywords") or []
            if not isinstance(kws, list):
                kws = []

        pats = build_patterns(name, atom.get("regex"), kws)
        hits = find_hits(pats, retro_texts)
        sc = compute_score(fm, hits, today)
        rows.append({
            "name": name, "old_score": atom.get("score", 0),
            "new_score": sc["score"], "tier": sc["tier"],
            "bd": sc["breakdown"], "hits": sorted(str(d) for d in hits),
            "_atom_ref": atom,
        })

    rows.sort(key=lambda r: (-r["new_score"], r["name"]))

    # 리포트
    print(f"# atom 자동 score 리포트 ({today})  —  {'APPLY' if apply else 'DRY-RUN'}\n")
    print(f"{'atom':<34}{'old':>7}{'new':>8}  tier  재발/최근  히트날짜")
    print("-" * 92)
    for r in rows:
        t = {0: "Hot", 1: "Warm", 2: "Cold"}[r["tier"]]
        bd = r["bd"]
        hits_s = ",".join(d[5:] for d in r["hits"][:5]) or "-"
        print(f"{r['name']:<34}{r['old_score']:>7}{r['new_score']:>8}  {t:<5}{bd['recurrence']:>2}/{bd['recent_refs']:<2}    {hits_s}")

    tier0 = sum(1 for r in rows if r["tier"] == 0)
    tier1 = sum(1 for r in rows if r["tier"] == 1)
    print("-" * 92)
    print(f"총 {len(rows)} atom | Hot {tier0} / Warm {tier1} / Cold {len(rows)-tier0-tier1}")

    if apply:
        for r in rows:
            r["_atom_ref"]["score"] = r["new_score"]
        manifest["atoms"] = sorted(atoms, key=lambda a: -a.get("score", 0))
        manifest["_autoscored"] = today.isoformat()
        MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n[ok] manifest score 갱신 + 정렬 완료 → {MANIFEST_PATH.name}")
    else:
        print("\n[dry-run] 변경 없음. 적용하려면 --apply")
    return 0


if __name__ == "__main__":
    sys.exit(main())
