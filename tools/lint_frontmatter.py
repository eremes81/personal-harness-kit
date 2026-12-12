#!/usr/bin/env python3
# ============================================================================
#  lint_frontmatter.py  —  atom · 회고 머리말 검사기 (SCHEMA.md 기준)
# ----------------------------------------------------------------------------
#  검사(오류 = exit 1):
#    [NO-FM]  머리말 없음              [REQ]    필수 필드 없음(name · description · metadata.type)
#    [NAME]   name ≠ 파일 이름          [TYPE]   metadata.type 이 허용 값 밖
#    [STATUS] status 가 허용 값 밖      [RX]     jit.regex 가 정규식으로 깨짐
#    [SCORE]  jit.score 가 숫자가 아님  [REL]    related: 목록이 없는 atom 을 가리킴
#    [FILE]   회고 파일 이름이 YYYY-MM-DD · YYYY-Www · YYYY-MM 꼴이 아님
#  알림(오류 아님):
#    [LINK]   본문 [[이름]] 이 아직 없는 atom 을 가리킴 — 「나중에 쓸 것」 표시로 허용
#
#  실행:  python tools/lint_frontmatter.py
#  의존성: 표준 라이브러리만.
# ============================================================================
from __future__ import annotations

import io
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as fm  # noqa: E402

if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

TYPES = {"user", "feedback", "project", "reference"}
STATUSES = {"", "pending", "active"}
RETRO_NAME = {"daily": r"\d{4}-\d{2}-\d{2}", "weekly": r"\d{4}-W\d{2}", "month": r"\d{4}-\d{2}"}


def check_common(rel: str, meta: dict | None, errors: list, warns: list) -> bool:
    if meta is None:
        errors.append(f"[NO-FM]  {rel}")
        return False
    for key in ("name", "description"):
        if not str(meta.get(key, "")).strip():
            errors.append(f"[REQ]    {rel}: {key} 없음")
    md = meta.get("metadata") if isinstance(meta.get("metadata"), dict) else {}
    t = str(md.get("type", "")).strip()
    if not t:
        errors.append(f"[REQ]    {rel}: metadata.type 없음")
    elif t not in TYPES:
        errors.append(f"[TYPE]   {rel}: metadata.type={t} (허용: {', '.join(sorted(TYPES))})")
    return True


def main() -> int:
    mem = fm.memory_dir()
    errors: list[str] = []
    warns: list[str] = []
    atoms = fm.atom_files(mem)
    names = {p.stem for p in atoms}

    for p in atoms:
        rel = p.name
        text = p.read_text(encoding="utf-8")
        meta = fm.parse(text)
        if not check_common(rel, meta, errors, warns):
            continue
        if str(meta.get("name", "")) != p.stem:
            errors.append(f"[NAME]   {rel}: name={meta.get('name')} ≠ 파일 이름 {p.stem}")
        st = str(meta.get("status", "")).strip().lower()
        if st not in STATUSES:
            errors.append(f"[STATUS] {rel}: status={st} (허용: pending · active · 비움)")
        jit = meta.get("jit")
        if jit is not None and not isinstance(jit, dict):
            errors.append(f"[REQ]    {rel}: jit 는 들여쓴 블록이어야 함")
        elif isinstance(jit, dict):
            if jit.get("regex"):
                try:
                    re.compile(str(jit["regex"]))
                except re.error as e:
                    errors.append(f"[RX]     {rel}: jit.regex 깨짐 — {e}")
            if "score" in jit and not isinstance(jit["score"], (int, float)):
                errors.append(f"[SCORE]  {rel}: jit.score={jit['score']!r} 는 숫자여야 함")
        rel_list = meta.get("related") or []
        for r in (rel_list if isinstance(rel_list, list) else [rel_list]):
            if str(r) and str(r) not in names:
                errors.append(f"[REL]    {rel}: related → {r} (없는 atom)")
        _, body = fm.split_doc(text)
        for link in sorted(set(re.findall(r"\[\[([^\]|#]+)", body))):
            if link.strip() not in names:
                warns.append(f"[LINK]   {rel}: [[{link.strip()}]] 아직 없음")

    retro = mem / "retro"
    for p in sorted(retro.rglob("*.md")) if retro.is_dir() else []:
        if p.name == "README.md":
            continue
        rel = p.relative_to(mem).as_posix()
        kind = "daily" if p.parent.name == "daily" else "weekly" if p.parent.name == "weekly" else "month"
        if not re.fullmatch(RETRO_NAME[kind], p.stem):
            errors.append(f"[FILE]   {rel}: {kind} 회고 이름 꼴이 아님(예: {RETRO_NAME[kind]})")
        meta = fm.read(p)
        if check_common(rel, meta, errors, warns) and str(meta.get("name", "")).lower() != p.stem.lower():
            errors.append(f"[NAME]   {rel}: name={meta.get('name')} ≠ 파일 이름 {p.stem}")

    for e in errors:
        print("❌ " + e)
    for w in warns:
        print("⚠  " + w)
    print(f"\n검사: atom {len(atoms)}개 · 회고 {sum(1 for _ in retro.rglob('*.md')) if retro.is_dir() else 0}개 · 오류 {len(errors)} · 알림 {len(warns)}  ({mem})")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
