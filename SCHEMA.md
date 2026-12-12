# 머리말(YAML frontmatter) 구조

이 키트의 메모리는 마크다운 파일 하나에 머리말 하나입니다. 머리말은 파일 맨 위 `---` 와 `---` 사이에 둡니다.
검사기는 `python tools/lint_frontmatter.py`, 파서는 `tools/frontmatter.py`(표준 라이브러리만) 입니다.

> 지원하는 YAML 모양: `key: value` · 인라인 목록 `[a, b]` · 인라인 맵 `{a: 1}` · **한 단계** 들여쓴 블록(`metadata:` · `jit:`).
> 여러 줄 문자열(`|` `>`)과 두 단계 이상 중첩은 쓰지 않습니다.

---

## 1. atom — `memory/<name>.md`

atom 하나에 규칙 · 결정 · 피드백 · 사실 **하나**만 둡니다.

```yaml
---
name: project_sample                  # 필수 · 파일 이름(.md 뺀 것)과 같다
description: "가상 프로젝트 — 목표 · 결정 · 진입 파일"   # 필수 · 한 줄 요약(색인 · 주입 판단)
scope: 개인                            # 선택 · 개인 | 공통
metadata:                             # 필수 · Claude Code 자동 메모리와 같은 꼴
  node_type: memory
  type: project                       # 필수 · user | feedback | project | reference
  originSessionId: <세션 ID>
  modified: 2026-01-05T00:00:00.000Z
status: pending                       # 선택 · pending = 승격 대기(주입 안 함) | active | 비움
keywords: [사이드 프로젝트, 일정 공유]   # 선택 · jit.regex 가 없을 때 정규식을 만든다 · 점수 매칭에 더한다
jit:                                  # 선택 · 있으면 build_manifest.py 가 주입 목록에 올린다
  regex: "사이드 프로젝트|일정 공유"     #   주입 조건(정규식). 상시 주입은 "."
  score: 70                           #   새로 올릴 때의 점수(이미 있으면 기존 점수 유지)
  scores: {orchestrator: 50, worker: 75}   # 역할별 점수(MEMORY_INJECT_ROLE)
related: [collab_rules]               # 선택 · 반드시 있는 atom 이름이어야 한다(검사기가 막음)
created: 2026-01-05                   # 선택 · 점수의 신규 보호 · 노후 감쇠에 쓴다
manual_weight: 0                      # 선택 · 점수에 더하는 수동 가중치
---

# 제목

규칙 한두 문장.

**Why:** 이 규칙이 생긴 사건 · 이유.

**How to apply:** 언제 · 어떻게 적용하나. 관련 atom 은 [[collab_rules]] 처럼 링크한다.
```

| type | 무엇을 적나 |
|---|---|
| `user` | 사용자 정보 · 선호 |
| `feedback` | 작업 방식에 대한 지시 · 교정 · 검증된 방법(Why · How to apply 붙임) |
| `project` | 진행 중인 일 · 목표 · 제약(날짜는 절대 날짜로) |
| `reference` | 바깥 자료 위치(주소 · 대시보드 · 일감 번호) |

- 본문 `[[이름]]` 링크는 아직 없는 atom 을 가리켜도 됩니다(「나중에 쓸 것」 표시). 검사기는 알림만 냅니다.
- `related:` 는 머리말이라 도구가 따라갑니다. 없는 atom 을 가리키면 오류입니다.

## 2. 회고 — `memory/retro/`

| 종류 | 파일 이름 | `name` | 쓰는 때 |
|---|---|---|---|
| 일간 | `daily/YYYY-MM-DD.md` | `YYYY-MM-DD` | 세션을 닫을 때(`session-end` 1단계 · `retro daily`) |
| 주간 | `weekly/YYYY-Www.md` | `YYYY-wWW`(소문자 허용) | 주말 · 주초(`retro weekly`) |
| 월간 | `YYYY-MM.md` | `YYYY-MM` | 월말(`retro monthly`) |

```yaml
---
name: 2026-01-05
description: "2026-01-05 일간 회고 — 한 줄 요약(이 줄이 MEMORY.md 「최근 일간」으로 올라간다)"
metadata:
  node_type: memory
  type: project
  originSessionId: <세션 ID>
---
```

일간 본문 절: 오늘 작업 · 결정 · 결정의 근거 · 판단 착오와 교정 · self-improving(만들 스킬 / 개선한 스킬 / 만들 atom / 개선할 atom) · 반복 발견 · 다음 세션 첫 작업.
「반복 발견」에 같은 것이 세 번 쌓이면 `retro promote` 로 `pending-` atom 을 만듭니다.

## 3. 주입 목록 — `memory/_jit_manifest.json`

`tools/build_manifest.py` 가 atom 머리말로 만듭니다. **손으로 고치지 않습니다.** 점수는 `tools/atom_autoscore.py --apply` 가 회고를 읽어 다시 매깁니다.

```json
{
  "version": 1,
  "atoms": [
    {"name": "project_sample", "path": "project_sample.md", "regex": "사이드 프로젝트|일정 공유",
     "score": 70.0, "scores": {"orchestrator": 50, "worker": 75}, "description": "..."}
  ],
  "config": {"max_matches": 3, "max_atom_body": 6000, "case_insensitive": true,
             "log_enabled": true, "default_role": "worker"}
}
```

## 4. 도구가 읽는 필드

| 도구 | 읽는 것 |
|---|---|
| `.claude/hooks/inject_memory.py` | 주입 목록의 regex · score · scores · path, config |
| `tools/build_manifest.py` | atom 의 name · description · status · keywords · jit |
| `tools/atom_autoscore.py` | 회고 본문 · atom 의 keywords · manual_weight · created |
| `tools/lint_frontmatter.py` | 모든 필드(위 규칙) |
| `tools/jit_check.py` | 주입 목록과 atom 파일 · MEMORY.md 색인의 어긋남 |

## 5. 흐름

```
새 atom    python tools/new_atom.py <type> <name> "<한 줄>" --regex "<조건>"
목록 갱신  python tools/build_manifest.py
검사       python tools/lint_frontmatter.py  →  python tools/jit_check.py
점수       python tools/atom_autoscore.py           (리포트)  →  --apply (반영)
```
