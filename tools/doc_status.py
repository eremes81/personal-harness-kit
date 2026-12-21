#!/usr/bin/env python3
# ============================================================================
#  doc_status.py  —  문서 올리기(초안 → 확정) · 내리기(→ 대체됨 · 폐기)  (SCHEMA.md §6)
# ----------------------------------------------------------------------------
#  왜: status 를 손으로 바꾸면 관문을 건너뛴다. 위 문서가 아직 초안인데 아래 문서를 확정하거나,
#      문서를 내렸는데 아래 문서의 parent 가 여전히 옛 문서를 가리켜 위계가 내린 문서에 매달린다.
#
#  사용:
#    python tools/doc_status.py promote <문서> [--version 1.0] [--ack-open] [--apply]
#    python tools/doc_status.py retire  <문서> --by <대신할 문서> [--apply]
#    python tools/doc_status.py retire  <문서> --drop [--apply]
#  기본은 미리보기다(파일을 바꾸지 않는다). --apply 를 붙여야 쓰고, 쓴 뒤 목차(INDEX.md)를 다시 만들고 검사한다.
#  종료 코드: 0 = 통과(미리보기 또는 씀) · 1 = 관문에 막힘(바꾼 파일 없음) · 2 = 사용법 · 없는 문서
#
#  올리기 관문(하나라도 걸리면 쓰지 않는다):
#    [STATE]  status 가 draft 가 아님
#    [LINT]   이 문서에 lint_docs 오류가 있음
#    [UP]     parent 가 확정이 아님 — 위 문서부터 올린다(내린 문서면 대신하는 문서로 바꾼다)
#    [REF]    refs 가 확정이 아님 — 같은 까닭
#    [EMPTY]  「의도」 절이 없거나 빈 절이 있음 — 적을 것이 없으면 「없음」이라고 적는다(「열린 질문」만 비워도 된다)
#    [OPEN]   남은 일 대장의 열린 항목(open · waiting)이 이 문서 이름을 적고 있음
#             → 닫거나, 이 문서를 막는 일이 아니라고 확인했으면 --ack-open
#  올리면: status → confirmed · updated → 오늘 · version 0.x(또는 없음) → 1.0(--version 으로 다른 값)
#
#  내리기 관문:
#    [STATE]  이미 superseded · deprecated
#    [BY]     --by 문서가 없음 · 자기 자신 · 레이어가 다름 · 내린 문서 · (확정 문서를 내릴 때) 아직 확정이 아님
#    [DEP]    --drop 인데 살아 있는 문서가 parent · refs 로 삼음 — 먼저 다른 문서로 바꾸거나 --by 로 내린다
#  내리면: status → superseded(+ superseded_by) 또는 deprecated · updated → 오늘,
#    살아 있는 문서의 parent · refs 에서 옛 문서를 --by 문서로 바꾼다(그 문서의 updated 는 두고 「읽어 볼 문서」로 알린다).
#    본문 [[옛 문서]] 링크는 지난 기록일 수 있어 고치지 않고 목록만 보인다.
#    파일은 옮기지 않는다 — 내린 문서도 목차에 회색으로 남아 무엇이 무엇을 대신했는지 보인다.
#  안 보는 것: 본문 내용이 위 문서와 맞는지, parent 가 바뀐 아래 문서의 내용(사람이 읽는다).
#  의존성: 표준 라이브러리만.
# ============================================================================
from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as fm  # noqa: E402
import lint_docs  # noqa: E402
import doc_index  # noqa: E402

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

RETIRED = lint_docs.RETIRED
OPEN_ITEM_LIVE = {"open": "열림", "waiting": "기다림"}
OPTIONAL_SECTIONS = {"열린 질문"}           # 확정 문서에서 비어 있는 것이 오히려 정상인 절
WORD = doc_index.STATUS_WORD
FM_RX = re.compile(r"^---\n(.*?)\n---\n?", re.S)
as_list = lint_docs.as_list


class Doc:
    def __init__(self, docs: Path, path: Path):
        raw = path.read_bytes().decode("utf-8")
        self.path = path
        self.stem = path.stem
        self.rel = path.relative_to(docs).as_posix()
        self.nl = "\r\n" if "\r\n" in raw else "\n"       # 쓸 때 원래 줄바꿈을 지킨다
        self.text = raw.replace("\r\n", "\n")
        self.meta = fm.parse(self.text) or {}

    @property
    def status(self) -> str:
        return str(self.meta.get("status", "")).strip()

    @property
    def layer(self) -> str:
        return str(self.meta.get("layer", "")).strip()

    @property
    def title(self) -> str:
        return str(self.meta.get("title", "") or self.stem)

    def links(self, key: str) -> list[str]:
        return as_list(self.meta.get(key))

    def save(self, text: str) -> None:
        self.path.write_bytes(text.replace("\n", self.nl).encode("utf-8"))
        self.text = text


def load(docs: Path) -> dict[str, Doc]:
    out: dict[str, Doc] = {}
    for p in fm.doc_files(docs):
        out.setdefault(p.stem, Doc(docs, p))       # 같은 이름이 둘이면 lint_docs 가 [DUP] 로 잡는다
    return out


def find(table: dict[str, Doc], name: str) -> Doc | None:
    return table.get(Path(name).stem if name.endswith(".md") else Path(name).name)


def word(status: str) -> str:
    return WORD.get(status, status or "없음")


# ---------- 머리말 한 줄씩 고치기 — 다른 줄 · 순서 · 줄 끝 주석은 그대로 둔다 ----------

def _field_rx(key: str) -> re.Pattern:
    return re.compile(rf"{re.escape(key)}:\s*(.*?)(\s+#\s.*)?$")


def raw_field(text: str, key: str) -> str | None:
    m = FM_RX.match(text)
    if not m:
        return None
    rx = _field_rx(key)
    for line in m.group(1).split("\n"):
        mm = rx.match(line)
        if mm:
            return mm.group(1)
    return None


def set_fields(text: str, updates: dict[str, str]) -> str:
    m = FM_RX.match(text)
    lines = m.group(1).split("\n")
    for key, val in updates.items():
        rx = _field_rx(key)
        for i, line in enumerate(lines):
            mm = rx.match(line)
            if mm:
                lines[i] = f"{key}: {val}{mm.group(2) or ''}"
                break
        else:
            lines.append(f"{key}: {val}")
    return "---\n" + "\n".join(lines) + "\n---\n" + text[m.end():]


def fmt_names(raw: str | None, names: list[str]) -> str:
    """원래 한 이름(스칼라)이었으면 스칼라로, 목록이었거나 여럿이면 인라인 목록으로."""
    if len(names) == 1 and not (raw or "").strip().startswith("["):
        return names[0]
    return "[" + ", ".join(names) + "]"


def next_version(raw: str | None, forced: str | None) -> str | None:
    """올릴 때 쓸 version. None = 지금 값을 그대로 둔다(이미 1.0 이상)."""
    if forced:
        return forced
    cur = (raw or "").strip().strip("\"'")
    m = re.fullmatch(r"(\d+)\.\d+(\.\d+)?", cur)
    if not cur or (m and int(m.group(1)) == 0):
        return "1.0"
    return None


# ---------- 관문 ----------

def section_problems(body: str) -> list[str]:
    names: list[str] = []
    empty: list[str] = []
    cur: str | None = None
    filled = fence = False
    for line in body.split("\n") + ["## <끝>"]:
        s = line.strip()
        if s.startswith(("```", "~~~")):
            fence = not fence
            filled = True
            continue
        if not fence and line.startswith("## "):
            if cur is not None and not filled and cur not in OPTIONAL_SECTIONS:
                empty.append(cur)
            cur, filled = line[3:].strip(), False
            names.append(cur)
            continue
        if s and not re.fullmatch(r"<!--.*?-->", s):
            filled = True
    out = []
    if "의도" not in names:
        out.append("「의도」 절이 없음 — 첫 절은 언제나 「의도」다")
    if empty:
        out.append("빈 절 " + " · ".join(f"「{n}」" for n in empty) + " — 적을 것이 없으면 「없음」이라고 적는다")
    return out


def lint_errors_for(docs: Path, rel: str) -> list[str]:
    errors, _, _ = lint_docs.lint(docs)
    rx = re.compile(rf"\]\s+{re.escape(rel)}(:|$)")
    return [e for e in errors if rx.search(e)]


def open_items_naming(stem: str) -> list[tuple[str, dict]]:
    """남은 일 대장(SCHEMA.md §7)에서 이 문서 이름을 적은 열린 항목."""
    base = fm.open_items_dir(fm.memory_dir())
    if not base.is_dir():
        return []
    rx = re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(stem)}(?![A-Za-z0-9_-])")
    hits = []
    for p in sorted(base.glob("*.md")):
        if p.name == "README.md":
            continue
        text = p.read_text(encoding="utf-8")
        meta = fm.parse(text) or {}
        if str(meta.get("status", "")).strip() in OPEN_ITEM_LIVE and rx.search(text):
            hits.append((p.stem, meta))
    return hits


def blocked(probs: list[str]) -> int:
    for p in probs:
        print("  ❌ " + p)
    print("\n막혔습니다 — 위를 고친 뒤 다시 돌립니다. 바꾼 파일은 없습니다.")
    return 1


def finish(docs: Path, changed: list[str]) -> int:
    idx = doc_index.refresh(docs)
    errors, warns, n = lint_docs.lint(docs)
    print(f"\n✅ 썼습니다: {' · '.join(changed)}" + (" · INDEX.md(목차 · 위계도)" if idx else ""))
    for e in errors:
        print("❌ " + e)
    for w in warns:
        print("⚠  " + w)
    print(f"검사: 문서 {n}개 · 오류 {len(errors)} · 알림 {len(warns)}")
    return 1 if errors else 0


# ---------- 올리기 ----------

def promote(docs: Path, a) -> int:
    table = load(docs)
    d = find(table, a.name)
    if d is None:
        print(f"❌ 없는 문서: {a.name}  (문서 폴더: {docs})")
        return 2
    if a.version and not lint_docs.VER_RX.fullmatch(a.version):
        print(f"❌ --version {a.version} — 숫자.숫자(.숫자) 꼴로 줍니다(v 접두 금지)")
        return 2
    print(f"올리기: {d.stem} 「{d.title}」 · {d.layer or '?'} · {word(d.status)} → 확정")

    if d.status != "draft":                                # 다른 관문은 볼 까닭이 없다
        return blocked([f"[STATE]  status 가 {d.status or '없음'} — 올리기는 초안(draft)만 한다"])
    probs: list[str] = []
    for e in lint_errors_for(docs, d.rel):
        probs.append(f"[LINT]   {e.strip()}  → python tools/lint_docs.py")
    for key, tag in (("parent", "[UP]    "), ("refs", "[REF]   ")):
        for n in d.links(key):
            t = table.get(n)
            if t is None or t.status == "confirmed":
                continue                                   # 없는 문서는 [LINT] 가 잡는다
            if t.status == "draft":
                probs.append(f"{tag} {key} {n}: 아직 초안 — {n} 부터 올린다")
            elif t.status in RETIRED:
                by = t.links("superseded_by")
                probs.append(f"{tag} {key} {n}: 내린 문서({word(t.status)}) — "
                             + (f"{by[0]} 로 바꾼다" if by else "다른 문서로 바꾼다"))
            else:
                probs.append(f"{tag} {key} {n}: status 가 {t.status or '없음'} — 확정 문서만 근거로 삼는다")
    _, body = fm.split_doc(d.text)
    probs += [f"[EMPTY]  {s}" for s in section_problems(body)]
    opens = open_items_naming(d.stem)
    if opens:
        names = "; ".join(f"{n}({OPEN_ITEM_LIVE[str(m.get('status')).strip()]} · {m.get('title', '')})" for n, m in opens)
        if a.ack_open:
            print(f"  ⚠ [OPEN] 남은 일이 이 문서를 적고 있으나 --ack-open 으로 넘어간다: {names}")
        else:
            probs.append(f"[OPEN]   남은 일 대장의 열린 항목이 이 문서를 적고 있음: {names}\n"
                         "             → 닫거나(python tools/open_items.py close <이름> --by \"<근거>\"), "
                         "이 문서를 막는 일이 아니면 --ack-open")
    if probs:
        return blocked(probs)

    updates = {"status": "confirmed", "updated": date.today().isoformat()}
    ver = next_version(raw_field(d.text, "version"), a.version)
    if ver:
        updates["version"] = ver
    for k, v in updates.items():
        print(f"  {d.stem}: {k} {raw_field(d.text, k) or '—'} → {v}")
    if not a.apply:
        print("\n미리보기입니다 — 쓰려면 --apply 를 붙입니다.")
        return 0
    d.save(set_fields(d.text, updates))
    return finish(docs, [d.rel])


# ---------- 내리기 ----------

def retire(docs: Path, a) -> int:
    table = load(docs)
    d = find(table, a.name)
    if d is None:
        print(f"❌ 없는 문서: {a.name}  (문서 폴더: {docs})")
        return 2
    goal = "superseded" if a.by else "deprecated"
    print(f"내리기: {d.stem} 「{d.title}」 · {d.layer or '?'} · {word(d.status)} → {word(goal)}"
          + (f" (대신: {a.by})" if a.by else ""))

    if d.status in RETIRED:
        return blocked([f"[STATE]  이미 {word(d.status)}"])
    probs: list[str] = []
    new = None
    if a.by:
        new = find(table, a.by)
        if new is None:
            probs.append(f"[BY]     없는 문서: {a.by}")
        elif new is d:
            probs.append("[BY]     자기 자신으로는 대신할 수 없다")
        else:
            if new.layer != d.layer:
                probs.append(f"[BY]     레이어가 다름({new.stem} = {new.layer or '?'}, {d.stem} = {d.layer or '?'}) — "
                             "같은 레이어 문서만 대신한다")
            if new.status in RETIRED:
                probs.append(f"[BY]     {new.stem} 도 내린 문서({word(new.status)})")
            elif d.status == "confirmed" and new.status != "confirmed":
                probs.append(f"[BY]     {new.stem}: 아직 {word(new.status)} — 먼저 올린다"
                             f"(python tools/doc_status.py promote {new.stem})")

    live = [t for t in table.values() if t is not d and t.status not in RETIRED]
    deps = [(t, key) for t in live if t is not new for key in ("parent", "refs") if d.stem in t.links(key)]
    lineage = [key for key in ("parent", "refs") if new is not None and new is not d and d.stem in new.links(key)]
    link_rx = re.compile(rf"\[\[{re.escape(d.stem)}(?=[\]|#])")
    body_links = [t.stem for t in live if link_rx.search(fm.split_doc(t.text)[1])]
    if a.drop and deps:
        probs.append("[DEP]    살아 있는 문서가 이 문서를 parent · refs 로 삼음: "
                     + " · ".join(f"{t.stem}({k})" for t, k in deps)
                     + "\n             → 그 문서들의 parent · refs 를 먼저 바꾸거나, 대신할 문서가 있으면 --by 로 내린다")
    if probs:
        return blocked(probs)

    updates = {"status": goal, "updated": date.today().isoformat()}
    if new is not None:
        updates["superseded_by"] = new.stem
    for k, v in updates.items():
        print(f"  {d.stem}: {k} {raw_field(d.text, k) or '—'} → {v}")
    rewrites: dict[Doc, dict[str, str]] = {}
    for t, key in deps:
        names: list[str] = []
        for n in t.links(key):
            m = new.stem if n == d.stem else n
            if m not in names:
                names.append(m)
        raw = raw_field(t.text, key)
        rewrites.setdefault(t, {})[key] = fmt_names(raw, names)
        print(f"  {t.stem}: {key} {raw} → {rewrites[t][key]}")
    if lineage:
        print(f"  남김(계보): {new.stem} 의 {' · '.join(lineage)} 가 옛 문서를 가리킨다 — 지난 판 근거라 그대로 둔다")
    if body_links:
        print(f"  본문 링크(고치지 않음): {' · '.join(body_links)} 의 [[{d.stem}]] — 지난 기록이면 두고, "
              f"지금 규칙을 가리키면 손으로 바꾼다")
    if rewrites:
        print(f"  읽어 볼 문서: {' · '.join(t.stem for t in rewrites)} — 위 문서 · 근거가 {new.stem} 로 바뀌었다. 내용이 맞는지 읽는다")
    if not a.apply:
        print("\n미리보기입니다 — 쓰려면 --apply 를 붙입니다.")
        return 0
    d.save(set_fields(d.text, updates))
    for t, ups in rewrites.items():
        t.save(set_fields(t.text, ups))
    return finish(docs, [d.rel] + [t.rel for t in rewrites])


def main() -> int:
    ap = argparse.ArgumentParser(description="문서 올리기(초안 → 확정) · 내리기(→ 대체됨 · 폐기). 기본은 미리보기")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("promote", help="올리기: 초안 → 확정(관문을 본 뒤)")
    p.add_argument("name", help="문서 이름(파일 이름에서 .md 뺀 것)")
    p.add_argument("--version", help="올린 뒤 version (기본: 0.x 이면 1.0, 이미 1.0 이상이면 그대로)")
    p.add_argument("--ack-open", action="store_true", help="이 문서를 적은 열린 남은 일이 이 문서를 막지 않는다고 확인함")
    p.add_argument("--apply", action="store_true", help="실제로 쓴다(없으면 미리보기)")
    r = sub.add_parser("retire", help="내리기: 대체됨(--by) · 폐기(--drop)")
    r.add_argument("name", help="문서 이름")
    g = r.add_mutually_exclusive_group(required=True)
    g.add_argument("--by", help="대신할 문서(같은 레이어) — 살아 있는 문서의 parent · refs 를 이 문서로 옮긴다")
    g.add_argument("--drop", action="store_true", help="대신할 문서 없이 폐기 — 이 문서를 삼은 살아 있는 문서가 없어야 한다")
    r.add_argument("--apply", action="store_true", help="실제로 쓴다(없으면 미리보기)")
    a = ap.parse_args()
    docs = fm.docs_dir()
    if not docs.is_dir():
        print(f"문서 폴더 없음 ({docs})")
        return 2
    return promote(docs, a) if a.cmd == "promote" else retire(docs, a)


if __name__ == "__main__":
    sys.exit(main())
