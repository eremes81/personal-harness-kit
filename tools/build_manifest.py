#!/usr/bin/env python3
# ============================================================================
#  build_manifest.py  —  atom 머리말(jit 블록)로 memory/_jit_manifest.json 을 다시 만든다
# ----------------------------------------------------------------------------
#  - memory/*.md 의 머리말을 읽는다(SCHEMA.md).
#  - `jit:` 블록(regex 또는 keywords)이 있고 status 가 pending 이 아닌 atom 만 주입 목록에 올린다.
#  - 이미 목록에 있던 atom 의 score · scores 는 그대로 둔다(atom_autoscore.py 가 매긴 값 보존).
#    새 atom 은 jit.score · jit.scores 를 쓴다(없으면 50).  --reset-scores 면 전부 머리말 값으로.
#  - config 블록은 그대로 둔다.
#  - 팀 메모리(team_memory/, SCHEMA.md §8)가 있으면 팀 atom 으로 team_memory/_jit_manifest.json 을 따로 만든다.
#    경로는 팀 폴더 기준이라 저장소째 팀원과 나눠도 그대로 맞는다. 새 팀 atom 의 기본 점수는 60.
#
#  실행:  python tools/build_manifest.py           (다시 쓰기)
#         python tools/build_manifest.py --check   (어긋났는지만, 어긋나면 exit 1)
#  다음:  python tools/lint_frontmatter.py  →  python tools/jit_check.py
#  의존성: 표준 라이브러리만.
# ============================================================================
from __future__ import annotations

import io
import json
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

DEFAULT_CONFIG = {"max_matches": 3, "max_atom_body": 6000, "case_insensitive": True,
                  "log_enabled": True, "log_prompt_chars": 0, "default_role": "worker",
                  "max_total_chars": 9000, "skip_machine_prompts": True, "reinject_every": 20}


def keywords_to_regex(words) -> str:
    words = [w for w in (words if isinstance(words, list) else [words]) if str(w).strip()]
    return "|".join(re.escape(str(w).strip()) for w in words)


def build(mem: Path, reset: bool = False, files: list[Path] | None = None,
          default_score: float = 50) -> tuple[dict, list[str]]:
    """mem = 목록을 둘 폴더(개인 = memory/, 팀 = team_memory/). 목록의 path 는 이 폴더 기준이다."""
    path = mem / "_jit_manifest.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    old_by_name = {a.get("name"): a for a in old.get("atoms", [])}
    atoms, notes = [], []
    for p in (fm.atom_files(mem) if files is None else files):
        meta = fm.read(p)
        if not meta:
            continue
        name = meta.get("name") or p.stem
        if str(meta.get("status", "")).lower() == "pending":
            notes.append(f"보류(pending) — {name}")
            continue
        jit = meta.get("jit") if isinstance(meta.get("jit"), dict) else {}
        regex = jit.get("regex") or (keywords_to_regex(meta["keywords"]) if meta.get("keywords") and jit else "")
        if not regex:
            notes.append(f"주입 안 함(jit 블록 없음) — {name}")
            continue
        entry = {"name": name, "path": p.relative_to(mem).as_posix(), "regex": str(regex),
                 "score": float(jit.get("score", default_score)),
                 "description": str(meta.get("description", ""))}
        for key in ("intent_regex", "exclude_regex"):
            if key in jit:
                entry[key] = jit[key]
        if isinstance(jit.get("scores"), dict):
            entry["scores"] = jit["scores"]
        prev = old_by_name.get(name)
        if prev and not reset:
            entry["score"] = prev.get("score", entry["score"])
            if "scores" in prev:
                entry["scores"] = prev["scores"]
        atoms.append(entry)
    atoms.sort(key=lambda a: (-float(a["score"]), a["name"]))
    out = {k: v for k, v in old.items() if k not in ("atoms",)}
    out.setdefault("version", 1)
    out.setdefault("description", "JIT 주입 목록 — tools/build_manifest.py 가 atom 머리말로 만든다. 손으로 고치지 않는다.")
    out["atoms"] = atoms
    out["config"] = old.get("config") or DEFAULT_CONFIG
    return out, notes


def _one(label: str, mem: Path, argv: list[str], **kw) -> int:
    new, notes = build(mem, reset="--reset-scores" in argv, **kw)
    path = mem / "_jit_manifest.json"
    text = json.dumps(new, ensure_ascii=False, indent=2) + "\n"
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    if "--check" in argv:
        same = json.loads(current or "{}").get("atoms") == new["atoms"] if current else False
        print(f"{label}주입 목록 {'= atom 머리말과 일치' if same else '≠ atom 머리말 — python tools/build_manifest.py 실행'} ({len(new['atoms'])}건, {mem})")
        return 0 if same else 1
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"{label}주입 목록 {len(new['atoms'])}건 → {path}")
    for n in notes:
        print(f"  · {n}")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    rc = _one("", fm.memory_dir(), argv)
    team = fm.team_dir()
    if team is not None:
        rc |= _one("팀 ", team, argv, files=fm.team_atom_files(team), default_score=60)
    return rc


if __name__ == "__main__":
    sys.exit(main())
