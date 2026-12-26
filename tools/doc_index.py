#!/usr/bin/env python3
# ============================================================================
#  doc_index.py  —  docs/INDEX.md (레이어별 목차 + 위계도 머메이드)를 머리말로 다시 만든다
# ----------------------------------------------------------------------------
#  사용:  python tools/doc_index.py           (쓰기)
#         python tools/doc_index.py --check   (INDEX.md 가 머리말과 어긋나면 exit 1, 쓰지 않음)
#  INDEX.md 는 손으로 고치지 않는다. 문서를 더하거나 parent · refs · status 를 바꾸면 다시 돌린다
#  (doc_status.py 로 올리거나 내리면 그 도구가 다시 만든다).
#  날짜 같은 실행 시점 값은 넣지 않는다 — 같은 문서면 언제 돌려도 같은 결과가 나와야 --check 가 뜻을 가진다.
# ============================================================================
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as fm  # noqa: E402

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # 다시 감싸지 않는다 — 다른 도구가 불러와도 출력이 닫히지 않게
    except Exception:
        pass

ORDER = ["L0", "L1", "L2", "L3", "meta"]
WORD = {"L0": "원칙 — 바뀌지 않는 것", "L1": "기본 규칙 · 공식", "L2": "시스템 사양",
        "L3": "구현 상세", "meta": "문서 관리"}
STATUS_WORD = {"draft": "초안", "confirmed": "확정", "superseded": "대체됨", "deprecated": "폐기"}


def as_list(v) -> list[str]:
    if v in (None, ""):
        return []
    return [str(x).strip() for x in (v if isinstance(v, list) else [v]) if str(x).strip()]


def node_id(stem: str) -> str:
    return "d_" + re.sub(r"[^A-Za-z0-9_]", "_", stem)


def label(s: str) -> str:
    return s.replace('"', "#quot;")


def build(docs: Path) -> str:
    rows = []
    for p in fm.doc_files(docs):
        meta = fm.read(p) or {}
        layer = str(meta.get("layer", "")).strip()
        rows.append({
            "stem": p.stem, "rel": p.relative_to(docs).as_posix(),
            "title": str(meta.get("title", "") or p.stem), "layer": layer if layer in ORDER else "meta",
            "status": str(meta.get("status", "")).strip(), "updated": str(meta.get("updated", "")).strip(),
            "parent": as_list(meta.get("parent")), "refs": as_list(meta.get("refs")),
            "by": as_list(meta.get("superseded_by")),
        })
    stems = {r["stem"] for r in rows}
    out = ["# 문서 목차", "",
           "<!-- 자동 생성: python tools/doc_index.py — 손으로 고치지 않는다 -->", "",
           f"문서 {len(rows)}개. 위에서 아래로 갈수록 구체적입니다. 아래 레이어 문서는 바로 위 레이어 문서(parent)에서 나옵니다.", ""]
    for layer in ORDER:
        group = sorted((r for r in rows if r["layer"] == layer), key=lambda r: r["stem"])
        if not group:
            continue
        out += [f"## {layer} · {WORD[layer]}", "", "| 문서 | 상태 | 갱신 | 위 문서 |", "|---|---|---|---|"]
        for r in group:
            st = STATUS_WORD.get(r["status"], r["status"] or "—")
            if r["status"] == "superseded" and r["by"]:
                st += " → " + " · ".join(f"`{n}`" for n in r["by"])
            up = " · ".join(r["parent"]) or "—"
            out.append(f"| [{r['title']}]({r['rel']}) `{r['stem']}` | {st} | {r['updated'] or '—'} | {up} |")
        out.append("")
    out += ["## 위계도", "", "굵은 화살표 = 위 문서(parent) → 아래 문서, 점선 = 근거로 삼는 문서(refs), "
            "「대체」 점선 = 내린 문서 → 대신하는 문서, 점선 테두리 = 초안, 회색 = 내린 문서(대체됨 · 폐기).", "",
            "```mermaid", "flowchart TD"]
    for layer in ORDER:
        group = sorted((r for r in rows if r["layer"] == layer), key=lambda r: r["stem"])
        if not group:
            continue
        out.append(f'    subgraph {layer}["{layer} · {label(WORD[layer])}"]')
        for r in group:
            cls = ":::draft" if r["status"] == "draft" else ":::old" if r["status"] in ("superseded", "deprecated") else ""
            out.append(f'        {node_id(r["stem"])}["{label(r["title"])}"]{cls}')
        out.append("    end")
    for r in sorted(rows, key=lambda r: r["stem"]):
        for n in r["parent"]:
            if n in stems:
                out.append(f"    {node_id(n)} ==> {node_id(r['stem'])}")
        for n in r["refs"]:
            if n in stems:
                out.append(f"    {node_id(n)} -.-> {node_id(r['stem'])}")
        if r["status"] == "superseded":
            for n in r["by"]:
                if n in stems:
                    out.append(f"    {node_id(r['stem'])} -. 대체 .-> {node_id(n)}")
    out += ["    classDef draft stroke-dasharray: 5 3", "    classDef old fill:#eeeeee,color:#888888", "```", ""]
    return "\n".join(out)


def refresh(docs: Path) -> bool:
    """INDEX.md 를 머리말로 다시 쓴다. 바뀌었으면 True. (doc_status.py 도 이것을 부른다)"""
    text = build(docs)
    target = docs / "INDEX.md"
    current = target.read_text(encoding="utf-8").replace("\r\n", "\n") if target.exists() else ""
    if current == text:
        return False
    with target.open("w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def main() -> int:
    docs = fm.docs_dir()
    if not docs.is_dir():
        print(f"문서 폴더 없음 ({docs})")
        return 0
    target = docs / "INDEX.md"
    if "--check" in sys.argv:
        current = target.read_text(encoding="utf-8").replace("\r\n", "\n") if target.exists() else ""
        if current == build(docs):
            print(f"목차 = 문서 머리말과 일치 ({target})")
            return 0
        print(f"목차가 낡았습니다 → python tools/doc_index.py ({target})")
        return 1
    if refresh(docs):
        print(f"✅ 목차를 다시 썼습니다: {target}")
    else:
        print(f"바뀐 것 없음: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
