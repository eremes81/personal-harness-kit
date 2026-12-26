#!/usr/bin/env python3
# ============================================================================
#  lint_frontmatter.py  —  atom · 회고 머리말 검사기 (SCHEMA.md 기준)
# ----------------------------------------------------------------------------
#  검사(오류 = exit 1):
#    [NO-FM]  머리말 없음              [REQ]    필수 필드 없음(name · description · metadata.type)
#    [NAME]   name ≠ 파일 이름          [TYPE]   metadata.type 이 허용 값 밖
#    [STATUS] status 가 허용 값 밖      [RX]     jit.regex 가 정규식으로 깨짐
#    [SCORE]  jit.score 가 숫자가 아님  [REL]    related: 목록이 없는 atom 을 가리킴
#    [DATE]   review_after 가 YYYY-MM-DD 날짜가 아님
#    [FILE]   회고 파일 이름이 YYYY-MM-DD · YYYY-Www · YYYY-MM 꼴이 아님
#    [DUP]    팀 atom 이름이 팀 안에서 겹침(하위 폴더가 달라도)
#  팀 메모리(team_memory/atoms/, SCHEMA.md §8)가 있으면 팀 atom 도 같은 규칙으로 본다.
#  팀 atom 의 related 는 팀 atom 만 가리켜야 한다(팀원 PC 에 내 개인 atom 은 없다).
#  알림(오류 아님):
#    [REVIEW] review_after 날짜가 됨 — 규칙을 다시 볼 때. 주입은 계속된다
#    [LINK]   본문 [[이름]] 이 아직 없는 atom 을 가리킴 — 「나중에 쓸 것」 표시로 허용
#    [SCOPE]  개인 atom 과 팀 atom 이름이 같음 — 주입은 둘 다 되지만 가리킬 때 헷갈린다
#
#  실행:  python tools/lint_frontmatter.py
#  의존성: 표준 라이브러리만.
# ============================================================================
from __future__ import annotations

import io
import re
import sys
from datetime import date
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


def check_atom(p: Path, rel: str, names: set, errors: list, warns: list) -> None:
    """atom 한 장. names = related · [[링크]] 가 가리켜도 되는 atom 이름들."""
    text = p.read_text(encoding="utf-8")
    meta = fm.parse(text)
    if not check_common(rel, meta, errors, warns):
        return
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
        for key in ("intent_regex", "exclude_regex"):
            if key not in jit:
                continue
            value = jit[key]
            if not isinstance(value, str) or not value.strip():
                errors.append(f"[RX]     {rel}: jit.{key} 는 빈 값이 아닌 정규식 문자열이어야 함")
                continue
            if not (jit.get("regex") or meta.get("keywords")):
                errors.append(f"[RX]     {rel}: jit.{key} 에는 기본 regex 또는 keywords 가 필요함")
            try:
                re.compile(value, re.IGNORECASE)
            except re.error as e:
                errors.append(f"[RX]     {rel}: jit.{key} 깨짐 — {e}")
        if "score" in jit and not isinstance(jit["score"], (int, float)):
            errors.append(f"[SCORE]  {rel}: jit.score={jit['score']!r} 는 숫자여야 함")
    if "review_after" in meta:
        if fm.iso_date(meta["review_after"]) is None:
            errors.append(f"[DATE]   {rel}: review_after={meta['review_after']!r} 는 YYYY-MM-DD 날짜여야 함")
        elif due := fm.review_due(meta, date.today()):
            warns.append(f"[REVIEW] {rel}: 다시 볼 날짜 {due} 가 됨 — 맞으면 날짜를 미루고, 아니면 고치거나 뺀다")
    rel_list = meta.get("related") or []
    for r in (rel_list if isinstance(rel_list, list) else [rel_list]):
        if str(r) and str(r) not in names:
            errors.append(f"[REL]    {rel}: related → {r} (없는 atom)")
    _, body = fm.split_doc(text)
    for link in sorted(set(re.findall(r"\[\[([^\]|#]+)", body))):
        if link.strip() not in names:
            warns.append(f"[LINK]   {rel}: [[{link.strip()}]] 아직 없음")


def main() -> int:
    mem = fm.memory_dir()
    errors: list[str] = []
    warns: list[str] = []
    atoms = fm.atom_files(mem)
    names = {p.stem for p in atoms}
    team = fm.team_dir()
    team_atoms = fm.team_atom_files(team) if team else []
    team_names = {p.stem for p in team_atoms}

    for p in atoms:                      # 개인 atom 은 개인 · 팀 atom 을 가리켜도 된다
        check_atom(p, p.name, names | team_names, errors, warns)
    for p in team_atoms:                 # 팀 atom 은 팀 atom 만
        check_atom(p, "team_memory/" + p.relative_to(team).as_posix(), team_names, errors, warns)
    for n in sorted(team_names):
        same = [q.relative_to(team).as_posix() for q in team_atoms if q.stem == n]
        if len(same) > 1:
            errors.append(f"[DUP]    team_memory: 팀 atom 이름 {n} 이 겹침 — {', '.join(same)}")
    for n in sorted(names & team_names):
        warns.append(f"[SCOPE]  {n}: 개인 atom 과 팀 atom 이름이 같음")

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
    team_note = f"(+ 팀 {len(team_atoms)}개)" if team else ""
    retro_n = sum(1 for _ in retro.rglob('*.md')) if retro.is_dir() else 0
    print(f"\n검사: atom {len(atoms)}개{team_note} · 회고 {retro_n}개 · 오류 {len(errors)} · 알림 {len(warns)}  ({mem})")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
