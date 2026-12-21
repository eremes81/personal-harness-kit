#!/usr/bin/env python3
# ============================================================================
#  lint_docs.py  —  문서 레이어(docs/) 머리말 검사기 (SCHEMA.md §6 기준)
# ----------------------------------------------------------------------------
#  검사(오류 = exit 1):
#    [NO-FM]  머리말 없음                [REQ]    필수 필드 없음(name · title · layer · status · updated)
#    [NAME]   name ≠ 파일 이름            [LAYER]  layer 가 L0 · L1 · L2 · L3 · meta 밖
#    [PREFIX] 파일 이름 접두 L<n>_ ≠ layer [STATUS] status 가 허용 값 밖
#    [DATE]   created · updated 가 YYYY-MM-DD 꼴이 아님
#    [VER]    version 이 숫자.숫자(.숫자) 꼴이 아님(v 접두 금지)
#    [REF]    parent · refs · superseded_by 가 없는 문서를 가리킴
#    [UP]     parent 가 더 위 레이어가 아님(L2 의 parent 는 L0 · L1 만) — 위계가 거꾸로 선다
#    [SUP]    status: superseded 인데 superseded_by 가 없음
#    [DUP]    하위 폴더에 같은 이름의 문서가 둘 — parent · refs 가 어느 쪽인지 모호하다
#  알림(오류 아님):
#    [DRAFT]  확정 문서가 초안을 parent · refs 로 삼음 — 근거가 아직 흔들린다
#    [ORPHAN] L1 ~ L3 문서에 parent 가 없음 — 어느 원칙에서 왔는지 모른다
#    [LINK]   본문 [[이름]] 이 아직 없는 문서를 가리킴
#    [RETIRED] 살아 있는 문서(초안 · 확정)가 내린 문서(대체됨 · 폐기)를 parent · refs 로 삼음
#             — 대신하는 문서로 바꾼다. 내린 문서의 superseded_by 문서가 옛 판을 refs 로 두는 것(계보)은 뺀다
#  안 보는 것: 본문 내용의 옳고 그름, refs 에 적지 않은 본문 속 언급, meta 문서의 위계.
#  올리기(초안 → 확정) · 내리기(→ 대체됨 · 폐기)는 doc_status.py 가 관문을 본 뒤 한다.
#
#  실행:  python tools/lint_docs.py          (문서 폴더 = HARNESS_DOCS_DIR 또는 docs/)
#  의존성: 표준 라이브러리만.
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

LAYERS = {"L0": 0, "L1": 1, "L2": 2, "L3": 3, "meta": None}
STATUSES = {"draft", "confirmed", "superseded", "deprecated"}
RETIRED = {"superseded", "deprecated"}
REQUIRED = ("name", "title", "layer", "status", "updated")
DATE_RX = re.compile(r"\d{4}-\d{2}-\d{2}")
VER_RX = re.compile(r"\d+\.\d+(\.\d+)?")
PREFIX_RX = re.compile(r"^(L\d)_")


def as_list(v) -> list[str]:
    if v in (None, ""):
        return []
    return [str(x).strip() for x in (v if isinstance(v, list) else [v]) if str(x).strip()]


def load(docs: Path, errors: list[str]) -> dict[str, tuple[Path, dict | None, str]]:
    out = {}
    for p in fm.doc_files(docs):
        text = p.read_text(encoding="utf-8")
        if p.stem in out:   # 하위 폴더에 같은 이름 — parent · refs 가 어느 쪽을 가리키는지 모호해진다
            errors.append(f"[DUP]    {p.relative_to(docs).as_posix()}: 같은 이름 {out[p.stem][0].relative_to(docs).as_posix()} 이 이미 있음")
            continue
        out[p.stem] = (p, fm.parse(text), text)
    return out


def lint(docs: Path) -> tuple[list[str], list[str], int]:
    errors: list[str] = []
    warns: list[str] = []
    table = load(docs, errors)
    metas = {stem: meta for stem, (_, meta, _) in table.items() if meta}
    for stem, (p, meta, text) in table.items():
        rel = p.relative_to(docs).as_posix()
        if meta is None:
            errors.append(f"[NO-FM]  {rel}")
            continue
        for key in REQUIRED:
            if not str(meta.get(key, "")).strip():
                errors.append(f"[REQ]    {rel}: {key} 없음")
        if meta.get("name") and str(meta["name"]) != stem:
            errors.append(f"[NAME]   {rel}: name={meta['name']} ≠ 파일 이름 {stem}")
        layer = str(meta.get("layer", "")).strip()
        if layer and layer not in LAYERS:
            errors.append(f"[LAYER]  {rel}: layer={layer} (허용: L0 · L1 · L2 · L3 · meta)")
        m = PREFIX_RX.match(p.name)
        if m and layer in LAYERS and m.group(1) != layer:
            errors.append(f"[PREFIX] {rel}: 파일 이름 접두 {m.group(1)} ≠ layer {layer}")
        status = str(meta.get("status", "")).strip()
        if status and status not in STATUSES:
            errors.append(f"[STATUS] {rel}: status={status} (허용: {' · '.join(sorted(STATUSES))})")
        for key in ("created", "updated"):
            v = str(meta.get(key, "")).strip()
            if v and not DATE_RX.fullmatch(v):
                errors.append(f"[DATE]   {rel}: {key}={v} (YYYY-MM-DD)")
        ver = str(meta.get("version", "")).strip()
        if ver and not VER_RX.fullmatch(ver):
            errors.append(f"[VER]    {rel}: version={ver} (예: 0.1 · 1.2.0, v 접두 금지)")

        parents = as_list(meta.get("parent"))
        refs = as_list(meta.get("refs"))
        sup = as_list(meta.get("superseded_by"))
        for key, names in (("parent", parents), ("refs", refs), ("superseded_by", sup)):
            for n in names:
                if n not in table:
                    errors.append(f"[REF]    {rel}: {key} → {n} (없는 문서)")
        mine = LAYERS.get(layer)
        for n in parents:
            pm = metas.get(n)
            if not pm or mine is None:
                continue
            up = LAYERS.get(str(pm.get("layer", "")).strip())
            if up is None or up >= mine:
                errors.append(f"[UP]     {rel}: parent {n}({pm.get('layer')})가 {layer} 보다 위 레이어가 아님")
        if status == "superseded" and not sup:
            errors.append(f"[SUP]    {rel}: status: superseded 인데 superseded_by 없음")
        if status == "confirmed":
            for n in parents + refs:
                if str((metas.get(n) or {}).get("status", "")).strip() == "draft":
                    warns.append(f"[DRAFT]  {rel}: 확정 문서가 초안({n})을 근거로 삼음")
        if status not in RETIRED:
            for key, names in (("parent", parents), ("refs", refs)):
                for n in names:
                    nm = metas.get(n) or {}
                    ns = str(nm.get("status", "")).strip()
                    if ns in RETIRED and stem not in as_list(nm.get("superseded_by")):
                        by = as_list(nm.get("superseded_by"))
                        hint = f"{by[0]} 로 바꾼다" if by else "다른 문서로 바꾼다"
                        warns.append(f"[RETIRED] {rel}: {key} → {n}: 내린 문서({ns}) — {hint}")
        if mine and mine >= 1 and not parents:
            warns.append(f"[ORPHAN] {rel}: {layer} 인데 parent 없음")
        _, body = fm.split_doc(text)
        for link in sorted(set(re.findall(r"\[\[([^\]|#]+)", body))):
            if link.strip() not in table:
                warns.append(f"[LINK]   {rel}: [[{link.strip()}]] 아직 없음")
    return errors, warns, len(table)


def main() -> int:
    docs = fm.docs_dir()
    if not docs.is_dir():
        print(f"문서 폴더 없음 — 검사할 것이 없습니다 ({docs})")
        return 0
    errors, warns, n = lint(docs)
    for e in errors:
        print("❌ " + e)
    for w in warns:
        print("⚠  " + w)
    print(f"\n검사: 문서 {n}개 · 오류 {len(errors)} · 알림 {len(warns)}  ({docs})")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
