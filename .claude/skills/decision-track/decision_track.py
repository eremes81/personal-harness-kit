#!/usr/bin/env python3
"""decision-track — 결정 카드 박제 + grep 영향 역추적 (Python 표준 라이브러리만 사용)

서브커맨드
  new    새 결정 카드(YAML) 생성. 필수 5칸만 채우고 선택 7칸은 빈 자리로 둠.
  find   새 결정 전에 과거 결정을 먼저 검색(중복·충돌 점검).
  trace  결정/atom ID로 영향 범위를 역추적(rg 또는 표준 라이브러리 fallback).
  index  결정 폴더를 스캔해 _index.json(status/scope/quarter 집계) 갱신.

외부 패키지 없음. PyYAML이 깔려 있으면 더 견고하게 파싱하지만, 없어도 동작한다.
설치(선택, 권장): pip install pyyaml
"""
import argparse
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys

# Windows 콘솔 기본 코드페이지(cp949 등)에서도 한글·em dash가 깨지지 않게 UTF-8 강제.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001  (Python<3.7 또는 비 TTY)
        pass

# ---- 선택 의존성: PyYAML (없으면 최소 파서로 fallback) -------------------
try:
    import yaml  # type: ignore
    _HAVE_YAML = True
except Exception:  # noqa: BLE001
    _HAVE_YAML = False


CARD_TEMPLATE = """\
---
# === 필수 5칸 (회의 직후 바로 채운다) ===
decision_id: {decision_id}
title: {title}
status: active            # active / superseded / deprecated
owner: {owner}            # 이 결정을 책임지는 사람(발의·소유자)
rationale:
  - {rationale}           # 6개월 뒤 "왜 그랬지?"에 답하는 칸. 여러 줄 가능.

# === 선택 7칸 (구현 단계에서 채운다. 비워둬도 카드는 살아 있다) ===
type: decision            # 예: policy_change / process_change / tool_choice
created: {created}
approved_by:              # 승인자(owner와 다를 수 있음)
approval_meeting:         # 근거가 된 회의/문서 ID
scope: []                 # 이 결정이 닿는 범위(부서·시스템·문서군)
content: |
  (결정 내용을 한두 문장으로. 예외가 있으면 여기 명시.)
affected_atoms: []        # 영향받는 핵심 개념/상수 ID. 추측 금지 — 모르면 "[확인 필요]"
affected_files: []        # 영향받는 파일/문서. 모르면 "[확인 필요]" 후보로만.
related_decisions:        # 그래프 간선. 실제 ID만, 추측 금지.
  # - supersedes: D...    # 이 결정이 대체한 과거 결정
  # - relates_to: D...    # 관련 결정(파생·예외 등)
---
"""


def _today() -> str:
    return _dt.date.today().isoformat()


def _quarter(date_str: str) -> str:
    try:
        d = _dt.date.fromisoformat(date_str)
    except Exception:  # noqa: BLE001
        return "Q?"
    return f"Q{(d.month - 1) // 3 + 1}"


def _slugify_seq(decisions_dir: str, year: str, quarter: str) -> int:
    """같은 분기 내 다음 순번을 디렉터리에서 자동 추정. 못 찾으면 1."""
    if not os.path.isdir(decisions_dir):
        return 1
    pat = re.compile(rf"D{year}_{quarter}_(\d+)", re.IGNORECASE)
    seqs = []
    for name in os.listdir(decisions_dir):
        m = pat.search(name)
        if m:
            seqs.append(int(m.group(1)))
    return (max(seqs) + 1) if seqs else 1


def cmd_new(args: argparse.Namespace) -> int:
    """새 결정 카드를 생성한다. id를 안 주면 D{YYYY}_Q{n}_{seq}로 자동 생성."""
    created = args.created or _today()
    decisions_dir = args.dir

    decision_id = args.id
    if not decision_id:
        year = created[:4]
        q = _quarter(created)
        seq = _slugify_seq(decisions_dir, year, q)
        decision_id = f"D{year}_{q}_{seq:03d}"

    card = CARD_TEMPLATE.format(
        decision_id=decision_id,
        title=args.title or "(제목 미정)",
        owner=args.owner or "[MISSING]",
        rationale=args.rationale or "(근거 미정)",
        created=created,
    )

    if args.stdout:
        sys.stdout.write(card)
        return 0

    os.makedirs(decisions_dir, exist_ok=True)
    out_path = os.path.join(decisions_dir, f"{decision_id}.yaml")
    if os.path.exists(out_path) and not args.force:
        sys.stderr.write(
            f"[!] 이미 존재: {out_path} (덮어쓰려면 --force)\n"
        )
        return 2
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(card)
    print(f"[OK] 결정 카드 생성: {out_path}")
    print(f"     decision_id = {decision_id}")
    print("     -> 필수 5칸(특히 rationale·owner)을 먼저 확정하세요.")
    return 0


def _have_rg() -> bool:
    return shutil.which("rg") is not None


def _search_files(roots, pattern, extensions):
    """rg가 있으면 rg, 없으면 표준 라이브러리로 파일을 훑어 매칭 경로를 반환."""
    if _have_rg():
        cmd = ["rg", "-l", "-i", pattern]
        for ext in extensions:
            cmd += ["--glob", f"*.{ext}"]
        cmd += list(roots)
        try:
            res = subprocess.run(
                cmd, capture_output=True, text=True, check=False
            )
            hits = [ln for ln in res.stdout.splitlines() if ln.strip()]
            return hits, "rg"
        except Exception:  # noqa: BLE001
            pass  # fallback 아래로

    # 표준 라이브러리 fallback
    rx = re.compile(re.escape(pattern), re.IGNORECASE)
    exts = {("." + e.lower()) for e in extensions}
    hits = []
    for root in roots:
        if os.path.isfile(root):
            paths = [root]
        else:
            paths = []
            for dirpath, _dirs, files in os.walk(root):
                for f in files:
                    paths.append(os.path.join(dirpath, f))
        for p in paths:
            if exts and os.path.splitext(p)[1].lower() not in exts:
                continue
            try:
                with open(p, "r", encoding="utf-8", errors="ignore") as fh:
                    if rx.search(fh.read()):
                        hits.append(p)
            except Exception:  # noqa: BLE001
                continue
    return hits, "python"


def cmd_find(args: argparse.Namespace) -> int:
    """새 결정 전에 과거 결정을 검색한다(중복·충돌 사전 점검). grep 역추적의 손버전."""
    roots = args.roots or [args.dir]
    exts = [e.strip(".") for e in args.ext.split(",") if e.strip()]
    hits, engine = _search_files(roots, args.term, exts)
    print(f"# 과거 결정 검색: \"{args.term}\"  (engine={engine})")
    if not hits:
        print("  (매칭 없음 — 같은 주제의 과거 결정이 안 보입니다. 새로 만들어도 충돌 가능성 낮음.)")
        return 0
    for h in hits:
        print(f"  {h}")
    print(f"\n[!] {len(hits)}건 매칭. 새 결정이 이들과 충돌/중복인지 먼저 확인하세요.")
    return 0


def cmd_trace(args: argparse.Namespace) -> int:
    """결정/atom ID로 영향 범위를 역추적한다. = '이걸 바꾸면 어디가 흔들리나' 지도."""
    roots = args.roots
    exts = [e.strip(".") for e in args.ext.split(",") if e.strip()]
    hits, engine = _search_files(roots, args.id, exts)
    print(f"# 영향 역추적: \"{args.id}\"  (engine={engine})")
    if not hits:
        print("  (매칭 없음)")
        print("  ⚠ ID가 한 글자라도 틀리면 0건이 나옵니다. 색인에서 실명을 먼저 확인하세요.")
        return 0
    for h in hits:
        print(f"  {h}")
    print(f"\n[=] {len(hits)}곳이 이 ID를 참조합니다 = 이걸 바꾸면 흔들리는 지점.")
    print("    카드의 affected_files/affected_atoms와 교차 검증하세요.")
    return 0


def _load_card(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as fh:
        text = fh.read()
    # frontmatter 블록만 추출
    m = re.search(r"^---\s*\n(.*?)\n---\s*$", text, re.DOTALL | re.MULTILINE)
    block = m.group(1) if m else text
    if _HAVE_YAML:
        try:
            return yaml.safe_load(block) or {}
        except Exception:  # noqa: BLE001
            pass
    # 최소 파서: 최상위 key: value 한 줄짜리만 (status/scope 집계용)
    data = {}
    for line in block.splitlines():
        mm = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if mm:
            key, val = mm.group(1), mm.group(2).strip()
            if val and not val.startswith("#"):
                data[key] = val
    return data


def cmd_index(args: argparse.Namespace) -> int:
    """결정 폴더를 스캔해 _index.json을 갱신한다(status/scope/quarter 집계)."""
    decisions_dir = args.dir
    if not os.path.isdir(decisions_dir):
        sys.stderr.write(f"[!] 폴더 없음: {decisions_dir}\n")
        return 2
    by_status, by_quarter = {}, {}
    cards = []
    for name in sorted(os.listdir(decisions_dir)):
        if not name.lower().endswith((".yaml", ".yml")):
            continue
        path = os.path.join(decisions_dir, name)
        data = _load_card(path)
        did = data.get("decision_id") or os.path.splitext(name)[0]
        status = str(data.get("status", "unknown")).split("#")[0].strip()
        created = str(data.get("created", "")).strip()
        q = f"{created[:4]}_{_quarter(created)}" if created else "unknown"
        by_status[status] = by_status.get(status, 0) + 1
        by_quarter[q] = by_quarter.get(q, 0) + 1
        cards.append({"decision_id": did, "status": status,
                      "created": created, "file": name})
    index = {
        "generated": _today(),
        "count": len(cards),
        "by_status": by_status,
        "by_quarter": by_quarter,
        "cards": cards,
    }
    out_path = os.path.join(decisions_dir, "_index.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, indent=2)
    print(f"[OK] 색인 갱신: {out_path}  (카드 {len(cards)}건)")
    print(f"     by_status = {by_status}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="decision_track",
        description="결정 카드 박제 + grep 영향 역추적 (표준 라이브러리만 사용)",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    pn = sub.add_parser("new", help="새 결정 카드 생성(필수 5칸)")
    pn.add_argument("--dir", default="decisions", help="카드 저장 폴더")
    pn.add_argument("--id", default="", help="decision_id (생략 시 자동 생성)")
    pn.add_argument("--title", default="", help="결정 제목")
    pn.add_argument("--owner", default="", help="책임자(발의·소유자)")
    pn.add_argument("--rationale", default="", help="결정 근거 한 줄")
    pn.add_argument("--created", default="", help="생성일 YYYY-MM-DD")
    pn.add_argument("--stdout", action="store_true", help="파일 대신 표준출력으로")
    pn.add_argument("--force", action="store_true", help="기존 파일 덮어쓰기")
    pn.set_defaults(func=cmd_new)

    pf = sub.add_parser("find", help="새 결정 전 과거 결정 검색")
    pf.add_argument("term", help="검색어")
    pf.add_argument("--dir", default="decisions", help="기본 검색 폴더")
    pf.add_argument("--roots", nargs="*", help="검색 경로(들). 생략 시 --dir")
    pf.add_argument("--ext", default="yaml,yml,md", help="확장자(쉼표)")
    pf.set_defaults(func=cmd_find)

    pt = sub.add_parser("trace", help="ID로 영향 범위 역추적")
    pt.add_argument("id", help="decision_id 또는 atom ID")
    pt.add_argument("--roots", nargs="+", required=True, help="검색 경로(들)")
    pt.add_argument("--ext", default="yaml,yml,md", help="확장자(쉼표)")
    pt.set_defaults(func=cmd_trace)

    pi = sub.add_parser("index", help="_index.json 갱신")
    pi.add_argument("--dir", default="decisions", help="카드 폴더")
    pi.set_defaults(func=cmd_index)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
