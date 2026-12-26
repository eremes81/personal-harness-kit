#!/usr/bin/env python3
# ============================================================================
#  frontmatter.py  —  atom · 회고 · 문서 · 남은 일 · 팀 메모리 머리말(YAML frontmatter) 공통 파서 + 폴더 찾기
# ----------------------------------------------------------------------------
#  PyYAML 없이 표준 라이브러리만으로, 이 키트가 쓰는 모양만 읽는다(SCHEMA.md 참조).
#    key: value                     스칼라(따옴표 있어도 됨, 숫자는 숫자로)
#    key: [a, b, "c d"]             인라인 목록
#    key: {orchestrator: 50, worker: 75}   인라인 맵
#    key:                           한 단계 중첩 맵(두 칸 이상 들여쓴 key: value 줄)
#      sub: value
#  여러 줄 문자열(| >)·두 단계 이상 중첩은 지원하지 않는다 — 쓰지 않는다.
# ============================================================================
from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path

SKIP_FILES = {"MEMORY.md"}                   # 색인은 atom 이 아니다


def memory_dir() -> Path:
    """메모리 폴더 찾기 — ① HARNESS_MEMORY_DIR ② 이 키트 안의 memory/
    ③ 열린 폴더(CLAUDE_PROJECT_DIR · GEMINI_PROJECT_DIR · 현재 폴더)의 memory/
    ④ 전역 설치: ~/.claude/projects/<CLAUDE_MEMORY_PROJECT_KEY>/memory  (훅과 같은 순서)"""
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
    key = os.environ.get("CLAUDE_MEMORY_PROJECT_KEY", "<프로젝트 키>")
    return Path.home() / ".claude" / "projects" / key / "memory"


def _scalar(v: str):
    v = v.strip()
    if not v:
        return ""
    if (v[0] == v[-1]) and v[0] in "\"'" and len(v) >= 2:
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        return [_scalar(x) for x in _split(v[1:-1]) if x.strip()]
    if v.startswith("{") and v.endswith("}"):
        out = {}
        for item in _split(v[1:-1]):
            if ":" in item:
                k, _, val = item.partition(":")
                out[k.strip().strip("\"'")] = _scalar(val)
        return out
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)
    if v in ("true", "false"):
        return v == "true"
    return v


def _split(s: str) -> list[str]:
    """쉼표로 나누되 따옴표·괄호 안의 쉼표는 무시한다."""
    parts, buf, depth, quote = [], [], 0, ""
    for ch in s:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = ""
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    parts.append("".join(buf))
    return parts


def split_doc(text: str) -> tuple[str | None, str]:
    """(머리말 원문, 본문). 머리말이 없으면 (None, 전체)."""
    if not text.startswith("---"):
        return None, text
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, re.S)
    if not m:
        return None, text
    return m.group(1), text[m.end():]


def _without_comment(value: str) -> str:
    """따옴표 밖에서 앞뒤에 공백이 있는 # 부터 주석으로 본다."""
    quote = ""
    escaped = False
    for i, ch in enumerate(value):
        if escaped:
            escaped = False
        elif quote:
            if ch == "\\" and quote == '"':
                escaped = True
            elif ch == quote:
                if quote == "'" and value.startswith("''", i):
                    escaped = True
                else:
                    quote = ""
        elif ch in "\"'" and (not i or value[i - 1].isspace() or value[i - 1] in "[{,:"):
            quote = ch
        elif ch == "#" and i and value[i - 1].isspace() and value[i + 1:i + 2].isspace():
            return value[:i].rstrip()
    return value


def parse(text: str) -> dict | None:
    """머리말을 dict 로. 머리말이 없으면 None."""
    raw, _ = split_doc(text)
    if raw is None:
        return None
    data: dict = {}
    parent = None
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if ":" not in line:
            continue
        key, _, val = line.strip().partition(":")
        key = key.strip()
        # 줄 끝 주석(값 뒤의 '  # ...')은 떼어 낸다 — 따옴표 안의 #는 남긴다
        val = _without_comment(val)
        if indent >= 2 and parent is not None:
            data[parent][key] = _scalar(val)
            continue
        if val.strip() == "":
            data[key] = {}
            parent = key
        else:
            data[key] = _scalar(val)
            parent = None
    return data


def read(path: Path) -> dict | None:
    return parse(path.read_text(encoding="utf-8"))


def iso_date(v) -> date | None:
    """YYYY-MM-DD 꼴이고 달력에 있는 날짜면 date, 아니면 None."""
    s = str(v).strip()
    try:
        return date.fromisoformat(s) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) else None
    except ValueError:
        return None


def review_due(meta: dict, today: date) -> date | None:
    """다시 볼 날짜(review_after)가 오늘이거나 지났으면 그 날짜, 아니면 None."""
    d = iso_date(meta.get("review_after", ""))
    return d if d and d <= today else None


def atom_files(mem: Path) -> list[Path]:
    """memory/ 바로 아래의 atom 파일들(색인 제외)."""
    return sorted(p for p in mem.glob("*.md") if p.name not in SKIP_FILES)


# ---------- 문서 레이어(docs/) — SCHEMA.md §6 ----------

DOC_SKIP = {"INDEX.md", "README.md"}         # 목차 · 안내는 레이어 문서가 아니다


def docs_dir() -> Path:
    """문서 폴더 찾기 — ① HARNESS_DOCS_DIR ② 열린 폴더(CLAUDE_PROJECT_DIR · GEMINI_PROJECT_DIR)의 docs/
    ③ 이 키트 안의 docs/ ④ 현재 폴더의 docs/. 없으면 ③ 자리를 돌려준다(새 문서를 만들 곳)."""
    env = os.environ.get("HARNESS_DOCS_DIR")
    if env:
        return Path(env).expanduser()
    kit = Path(__file__).resolve().parents[1] / "docs"
    bases = [Path(os.environ[v]) / "docs" for v in ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR") if os.environ.get(v)]
    for d in (*bases, kit, Path.cwd() / "docs"):
        if d.is_dir():
            return d
    return kit


def doc_files(docs: Path) -> list[Path]:
    """docs/ 아래(하위 폴더 포함)의 레이어 문서들. 목차 · 안내와 _ 로 시작하는 폴더(보관 등)는 뺀다."""
    if not docs.is_dir():
        return []
    return sorted(p for p in docs.rglob("*.md")
                  if p.name not in DOC_SKIP and not any(part.startswith("_") for part in p.relative_to(docs).parts[:-1]))


def open_items_dir(mem: Path) -> Path:
    """남은 일 대장 — 메모리 폴더 안 open_items/ (비공개 메모리 저장소와 함께 동기화된다)."""
    return mem / "open_items"


# ---------- 팀 메모리(team_memory/) — SCHEMA.md §8 ----------

TEAM_SKIP = {"README.md"}


def team_dir() -> Path | None:
    """팀 메모리 폴더 찾기 — ① HARNESS_TEAM_DIR(값이 off 면 끈다) ② 열린 폴더(CLAUDE_PROJECT_DIR ·
    GEMINI_PROJECT_DIR)의 team_memory/ ③ 현재 폴더의 team_memory/. 없으면 None(팀 층을 쓰지 않는다 = 기본).
    키트 안의 예시(examples/team_memory/)는 찾지 않는다. 선택 기능이라 처음부터 꺼져 있어야 해서다
    (2026-12-14 외부 리뷰: 빈 개인 프로젝트에서 가상 팀원 문구와 예시 팀 규칙이 떴다).
    주입 훅(inject_memory.py) · 세션 시작 훅(team_line.py)도 같은 순서로 찾는다."""
    env = os.environ.get("HARNESS_TEAM_DIR")
    if env:
        return None if env.strip().lower() == "off" else Path(env).expanduser()
    bases = [Path(os.environ[v]) / "team_memory" for v in ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR") if os.environ.get(v)]
    for d in (*bases, Path.cwd() / "team_memory"):
        if (d / "atoms").is_dir():
            return d
    return None


def team_atom_files(team: Path) -> list[Path]:
    """team_memory/atoms/ 아래(하위 폴더 포함)의 팀 atom. 안내 파일과 _ 로 시작하는 폴더는 뺀다."""
    atoms = team / "atoms"
    if not atoms.is_dir():
        return []
    return sorted(p for p in atoms.rglob("*.md")
                  if p.name not in TEAM_SKIP and not any(part.startswith("_") for part in p.relative_to(atoms).parts[:-1]))
