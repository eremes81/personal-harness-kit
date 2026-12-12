#!/usr/bin/env python3
# ============================================================================
#  frontmatter.py  —  atom · 회고 머리말(YAML frontmatter) 공통 파서 + 메모리 폴더 찾기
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
        val = re.sub(r"\s+#\s.*$", "", val) if not val.strip().startswith(("\"", "'")) else val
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


def atom_files(mem: Path) -> list[Path]:
    """memory/ 바로 아래의 atom 파일들(색인 제외)."""
    return sorted(p for p in mem.glob("*.md") if p.name not in SKIP_FILES)
