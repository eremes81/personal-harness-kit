# 머리말(YAML frontmatter) 구조

이 키트의 메모리 · 문서 · 남은 일은 마크다운 파일 하나에 머리말 하나입니다. 머리말은 파일 맨 위 `---` 와 `---` 사이에 둡니다.
검사기는 `python tools/lint_frontmatter.py`(atom · 회고 · 팀 atom, §8) · `tools/lint_docs.py`(문서, §6) · `tools/open_items.py check`(남은 일, §7), 파서는 `tools/frontmatter.py`(표준 라이브러리만) 입니다.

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
  # intent_regex: "확인|검사"          #   선택 · 같은 구간에서 추가로 맞아야 하는 정규식
  # exclude_regex: "하지 마|하지 말"   #   선택 · 같은 구간에서 맞으면 제외
  score: 70                           #   새로 올릴 때의 점수(이미 있으면 기존 점수 유지)
  scores: {orchestrator: 50, worker: 75}   # 역할별 점수(MEMORY_INJECT_ROLE)
related: [collab_rules]               # 선택 · 반드시 있는 atom 이름이어야 한다(검사기가 막음)
review_after: 2026-07-05              # 선택 · 다시 볼 날짜. 지나도 주입은 계속되고 알림만 뜬다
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
             "log_enabled": true, "log_prompt_chars": 0, "default_role": "worker",
             "max_total_chars": 9000, "overflow_head_chars": 1000, "skip_machine_prompts": true, "reinject_every": 20}
}
```

`config` 의 전달 관련 값은 모두 선택입니다. 없으면 괄호 안의 값으로 돕니다.

| 값 | 뜻 |
|---|---|
| `max_total_chars` (9000) | 한 번에 내보내는 글자 수 상한. 0 이면 상한이 없습니다. Claude Code 는 훅 하나의 문맥이 10,000자를 넘으면 앞 2,000자만 남기므로 9000 이하로 둡니다 |
| `overflow_head_chars` (1000) | 상한을 넘칠 때 고른 atom 마다 먼저 보장하는 앞부분. 남는 자리는 점수 순으로 채우고, 잘린 atom 에는 전체 파일 경로를 붙입니다. 앞부분조차 못 싣는 atom 은 「이름 · 설명 · 경로」 한 줄로 나갑니다. 0 이면 통째로 들어가는 atom 만 본문을 싣고 나머지는 한 줄로 나갑니다. 중요한 내용을 atom 의 앞쪽에 두어야 하는 이유입니다 |
| `log_enabled` (true) · `log_prompt_chars` (0) | 주입 기록(`_injection_log.txt`)을 남길지 · 요청 글의 앞 몇 글자를 함께 적을지. 0 이면 요청 글을 적지 않습니다. 환경변수 `HARNESS_INJECTION_LOG=off` 는 기록을 통째로 끕니다 |
| `rule_menu_chars` (0) | 규칙 차림표의 글자 수 상한. 0 이면 내지 않습니다. 켜면(예: 2000) 본문이 안 나간 규칙의 「이름 — 설명 → 경로」를 함께 내보내고, 대화 중인 모델이 해당하는 파일을 골라 읽습니다. `max_total_chars` 에서 본문을 싣고 남은 자리만 쓰고, `reinject_every` 간격으로만 다시 나갑니다. 설명이 없는 규칙은 빠집니다. 모델이 읽은 규칙은 주입 기록에 남지 않으므로 `rule_report.py` 의 0회 규칙에 섞여 보일 수 있습니다. [비교 시험](benchmarks/rule_menu_v1/README.md) |
| `skip_machine_prompts` (true) | 백그라운드 작업 알림처럼 사람이 치지 않은 프롬프트에는 넣지 않습니다 |
| `reinject_every` (0) | 같은 세션에서 이미 본문을 다 넣은 atom 을 다시 넣기까지의 프롬프트 수. 앞부분만 나간 atom 은 다음에 걸릴 때 다시 자리를 얻습니다. 0 이면 프롬프트마다 넣습니다. 세션을 가리는 값을 보내지 않는 도구에서는 적용되지 않습니다. 기록은 `.claude/state/inject/` 에 이름과 숫자만 남고, 대화가 압축되거나 비워지면 지워집니다 |

### 선택형 구간별 조건 (호환성 유지)

`jit.intent_regex`와 `jit.exclude_regex`는 선택 항목이며, 머리말에서 주입 목록의 같은 이름으로 복사합니다. 하나라도 있으면 물음표(`?`·`？`), 느낌표(`!`·`！`), 세미콜론(`;`·`；`), 온점(`。`)과 줄바꿈에서 입력을 나눕니다. 마침표(`.`)는 뒤에 공백이 오거나 입력이 끝날 때만 경계로 봅니다. 따라서 `config.json`과 `v3.8`은 한 구간에 남습니다. 한 구간 안에서 기본 `regex`가 맞고, 지정한 `intent_regex`도 맞으며, 지정한 `exclude_regex`는 맞지 않아야 합니다. 어느 구간 하나가 조건을 채우면 해당 atom이 후보가 됩니다. 둘 다 없으면 기존의 전체 입력에 대한 regex 검색 그대로입니다. 우선순위와 max_matches, max_atom_body는 바뀌지 않습니다.

```console
python tools/new_atom.py feedback data_check "데이터 검사" --regex "데이터|data" --intent-regex "검사|validate" --exclude-regex "하지 마|do not"
python tools/build_manifest.py
python tools/lint_frontmatter.py
python tools/jit_check.py
```

두 새 조건은 비어 있지 않은 정규식 문자열이어야 하며 기본 regex 또는 keywords와 함께 사용합니다. 새 플래그에서 큰따옴표·줄바꿈을 거부합니다(간단한 머리말 파서 한계). 깨진 조건은 검사에서 오류가 되고 훅에서는 그 atom만 제외합니다. 기본 `regex`, `intent_regex`, `exclude_regex` 중 하나라도 `(a*)*b`처럼 무제한 반복 안에 무제한 반복이 있으면 훅은 해당 atom을 건너뛰고 `tools/jit_check.py`가 오류로 알립니다. `(기획.*) *정리`에서 괄호 뒤의 `*`는 공백을 반복하므로 허용합니다. 이는 문법 분석이나 의미 검색이 아닙니다. 한 구간 안에서 무관한 의도가 섞이거나 부정이 겹치면 오탐·누락이 가능합니다. rule_report와 atom_autoscore의 문자열 기반 중복·회고 지표는 여전히 기본 regex/keywords 중심의 참고 자료입니다. 정확한 전달 여부는 훅 출력으로 확인하세요. [벤치마크 비교](benchmarks/rule_retrieval_v2/README.md).

## 4. 도구가 읽는 필드

| 도구 | 읽는 것 |
|---|---|
| `.claude/hooks/inject_memory.py` | 주입 목록(개인 · 팀)의 regex · intent_regex · exclude_regex · score · scores · path, config |
| `tools/build_manifest.py` | atom 의 name · description · status · keywords · jit |
| `tools/atom_autoscore.py` | 회고 본문 · atom 의 keywords · manual_weight · created |
| `tools/lint_frontmatter.py` | 모든 필드(위 규칙) |
| `tools/rule_report.py` | 주입 기록 · 주입 목록(개인 · 팀)의 regex · atom 의 review_after · related · created |
| `tools/jit_check.py` | 주입 목록과 atom 파일 · MEMORY.md 색인의 어긋남, config 의 전달 관련 값, 팀 주입 목록(§8) |
| `tools/delivery_audit.py` | Claude Code 세션 기록의 훅 기록 줄(주입 · 세션 시작 훅)과 저장된 훅 출력 파일. 주입 목록은 읽지 않음 |
| `.claude/hooks/team_line.py` | `team_memory/users.md` 표 · `<이름>/context.md` · 팀 주입 목록 개수 (§8) |
| `tools/lint_docs.py` · `tools/doc_index.py` · `tools/doc_status.py` | 문서의 name · title · layer · status · version · created · updated · parent · refs · superseded_by (§6), 올리기는 남은 일의 status 도 (§7) |
| `tools/open_items.py` · `.claude/hooks/open_items_line.py` | 남은 일의 name · title · owner · status · priority · created · until · resolved_by (§7) |
| `tools/handoff_close.py` | 인계 문서의 status 와 근거 필드 (§7) |

## 5. 흐름

```
새 atom    python tools/new_atom.py <type> <name> "<한 줄>" --regex "<조건>"
팀 atom    python tools/new_atom.py <type> <name> "<한 줄>" --regex "<조건>" --team   (회고 합의 뒤, §8)
목록 갱신  python tools/build_manifest.py           (개인 · 팀 목록을 각각)
검사       python tools/lint_frontmatter.py  →  python tools/jit_check.py
점수       python tools/atom_autoscore.py           (리포트)  →  --apply (반영)
보고       python tools/rule_report.py               (주입 횟수 · 0회 규칙 · 다시 볼 규칙 · 충돌 후보, 읽기 전용)
전달 확인  python tools/delivery_audit.py            (고른 규칙이 AI 에게 닿았는지 · 느린 세션 시작 훅, 읽기 전용)
새 문서    python tools/new_doc.py <layer> <name> "<제목>" --parent <위 문서>
문서 검사  python tools/lint_docs.py  →  python tools/doc_index.py   (목차 · 위계도 다시 만들기)
올리기     python tools/doc_status.py promote <문서>  →  --apply      (초안 → 확정)
내리기     python tools/doc_status.py retire <문서> --by <대신할 문서> | --drop  →  --apply
남은 일    python tools/open_items.py add | wait | close | list | check
인계 닫기  python tools/handoff_close.py <인계> --apply
```

## 6. 문서 레이어 — `docs/<name>.md`

기획 · 설계 문서를 위계(레이어)로 나눠 둡니다. 아래 레이어 문서는 바로 위 레이어 문서에서 나옵니다. 문서 폴더를 찾는 순서는 `HARNESS_DOCS_DIR` → 열린 폴더의 `docs/` → 키트 안 `docs/` → 현재 폴더의 `docs/` 입니다. `INDEX.md` · `README.md` 와 `_` 로 시작하는 폴더(보관 등)는 레이어 문서로 보지 않습니다.

```yaml
---
name: L2_calendar                     # 필수 · 파일 이름(.md 뺀 것)과 같다. L0 ~ L3 은 앞에 L<n>_ 를 붙인다(new_doc.py 가 붙임)
title: "달력 화면 사양"                 # 필수 · 사람이 읽는 제목
layer: L2                             # 필수 · L0 | L1 | L2 | L3 | meta
status: confirmed                     # 필수 · draft | confirmed | superseded | deprecated
version: 0.3                          # 선택 · 숫자.숫자(.숫자), v 접두 금지
created: 2026-01-04                   # 선택 · YYYY-MM-DD
updated: 2026-01-05                   # 필수 · YYYY-MM-DD
parent: L1_rules                      # L1 ~ L3 권장 · 바로 위 레이어 문서(더 위 레이어여야 한다)
refs: [L0_vision]                     # 선택 · 근거로 삼는 문서(반드시 있는 문서)
superseded_by: L2_calendar_v2         # status: superseded 일 때 필수 · 대신하는 문서
---
```

| layer | 무엇을 적나 | 본문 첫 절(new_doc.py 틀) |
|---|---|---|
| `L0` | 바뀌지 않는 원칙 · 하지 않을 것 | 의도 · 바뀌지 않는 것 · 하지 않는 것 · 판단 기준 |
| `L1` | 기본 규칙 · 공식 · 값 | 의도 · 규칙 · 공식 · 값 · 예외 |
| `L2` | 시스템 하나의 사양 | 의도 · 범위 · 구조 · 규칙 · 열린 질문 |
| `L3` | 화면 · 기능 하나의 구현 상세 | 의도 · 흐름 · 데이터 · 예외 처리 · 확인 방법 |
| `meta` | 문서 관리용(표준 · 안내) — 위계 검사에서 뺀다 | 의도 · 내용 |

| status | 뜻 |
|---|---|
| `draft` | 초안 — 아직 흔들린다. 확정 문서가 이것을 근거로 삼으면 알림 |
| `confirmed` | 확정 |
| `superseded` | 다른 문서가 대신한다(`superseded_by` 필수) |
| `deprecated` | 더 쓰지 않는다(대신할 문서가 없을 수도 있다) |

검사(`lint_docs.py`) — 오류: 머리말 없음 · 필수 필드 · 이름 ≠ 파일 이름 · 허용 값 밖 · 파일 이름 접두 ≠ layer · 날짜 · 버전 꼴 · 없는 문서를 가리킴 · **parent 가 더 위 레이어가 아님(위계가 거꾸로)** · superseded 인데 대신할 문서 없음 · 하위 폴더에 같은 이름의 문서. 알림: 확정 문서가 초안을 근거로 삼음 · L1 ~ L3 인데 parent 없음 · 본문 `[[이름]]` 이 아직 없는 문서 · 살아 있는 문서가 내린 문서(대체됨 · 폐기)를 근거로 삼음(대신하는 문서가 옛 판을 refs 로 두는 계보는 뺀다).
목차(`doc_index.py`) — `docs/INDEX.md` 에 레이어별 표와 위계도(머메이드)를 머리말로 다시 씁니다. 손으로 고치지 않습니다. `--check` 는 낡았는지만 봅니다. 대체된 문서는 표에 「대체됨 → 대신하는 문서」로, 위계도에 「대체」 점선으로 보입니다.

**올리기 · 내리기(`doc_status.py`)** — status 는 손으로 바꾸지 않고 이 도구로 바꿉니다. 손으로 바꾸면 관문을 건너뛰고, 내린 문서 아래에 문서가 매달린 채 남습니다. 기본은 미리보기이고 `--apply` 를 붙여야 씁니다. 쓴 뒤 목차를 다시 만들고 검사합니다.

| 명령 | 관문(하나라도 걸리면 쓰지 않음) | 하는 일 |
|---|---|---|
| `promote <문서>` (올리기) | 초안인지 · 이 문서의 검사 오류 0 · parent · refs 가 모두 확정 · 「의도」 절이 있고 빈 절이 없음(「열린 질문」만 비워도 됨, 적을 것이 없으면 「없음」) · 남은 일 대장(§7)의 열린 항목이 이 문서 이름을 적고 있지 않음(막는 일이 아니면 `--ack-open`) | `status: confirmed` · `updated` = 오늘 · `version` 0.x → 1.0(`--version` 으로 다른 값) |
| `retire <문서> --by <대신할 문서>` (내리기) | 아직 내리지 않았는지 · 대신할 문서가 같은 레이어 · 내린 문서가 아님 · 확정 문서를 내릴 때는 대신할 문서도 확정 | `status: superseded` · `superseded_by` · `updated`. 살아 있는 문서의 parent · refs 에서 옛 문서를 대신할 문서로 바꾸고 「읽어 볼 문서」로 알린다 |
| `retire <문서> --drop` (폐기) | 살아 있는 문서가 이 문서를 parent · refs 로 삼지 않음 | `status: deprecated` · `updated` |

- 파일은 옮기지 않습니다. 내린 문서도 목차에 회색으로 남아 무엇이 무엇을 대신했는지 보입니다.
- 본문 `[[옛 문서]]` 링크는 지난 기록일 수 있어 고치지 않고 목록만 보입니다. 대신하는 문서가 옛 판을 refs 로 두는 것(계보)도 그대로 둡니다.
- 안 보는 것: 본문 내용이 위 문서와 맞는지, parent 가 바뀐 아래 문서의 내용. 사람이 읽습니다.

## 7. 남은 일 대장 — `memory/open_items/<name>.md` · 인계 닫기

해결하지 못한 남은 일을 항목 하나에 파일 하나로 둡니다. 세션을 열 때마다 `open_items_line` 훅이 열린 항목(open · waiting)을 사람별로 세어 한 줄로 알립니다. 대장에 넣은 것은 저장이지 해결이 아닙니다.

```yaml
---
name: weekly-view-slot-size           # 필수 · 파일 이름과 같다(영문 소문자 · 숫자 · _ · - 3 ~ 80자)
title: "주간 보기 시간 칸을 정한다"      # 필수 · 한 줄 내용
owner: me                             # 필수 · me(사용자 판단) | ai(AI 몫) | check(직접 확인) | other:<누구>
status: open                          # 필수 · open | waiting | done | dropped
priority: high                        # 선택 · 값은 high 하나. 목록 · 세션 시작 줄에서 오래된 순보다 앞에 선다
created: 2026-01-05                   # 필수 · YYYY-MM-DD
origin: "docs/L2_calendar.md 열린 질문" # 선택 · 생긴 곳
until: "시험 서버 배포 뒤"              # status: waiting 일 때 필수 · 풀리는 조건
resolved_by: "커밋 abc1234"             # status: done · dropped 일 때 필수 · 닫는 근거
---
```

**인계 문서 닫기** — 압축 인계 훅(`compact_handoff`)이 쓰게 하는 인계 문서는 일이 끝나면 머리말에 아래 넷 가운데 하나를 적고 `python tools/handoff_close.py <인계> --apply` 로 닫습니다(같은 폴더 `_completed/` 로 옮김). 다른 문서에 옮겨 적기만 한 것은 근거가 아닙니다.

| status | 함께 적는 필드 |
|---|---|
| `resolved` | `resolved_by` — 해결한 커밋 · 문서 · 확인 결과 |
| `registered` | `registered_in` — `open_items/<이름>`(대장에 실제로 있어야 한다) |
| `closed` | `closed_reason` — 더 쓰지 않는 까닭 |
| `superseded` | `superseded_by` — 대신하는 인계 |

## 8. 팀 메모리 — `team_memory/` (선택 층)

여러 사람이 같은 하네스를 쓸 때만 켭니다. **기본은 꺼져 있습니다** — 키트의 예시(`examples/team_memory/`)를 프로젝트 루트에 `team_memory/` 로 복사하고 가상 팀원 · 예시 규칙을 바꾸면 켜집니다. 프로젝트 저장소에 `team_memory/` 를 두고 팀원 모두가 함께 받습니다. 개인 `memory/` 는 그대로 각자의 것입니다. 처음 만든 곳은 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) 의 같은 이름 폴더이고, 이 키트는 도구 쪽(주입 · 검사 · 세션 시작 줄)을 붙였습니다.

```
team_memory/
├── users.md            팀원 명부 — 이름(폴더) · 작업 폴더 단서 · 비고 (세션 시작 줄이 사람을 특정한다)
├── _jit_manifest.json  팀 주입 목록 — build_manifest.py 가 만든다. path 는 이 폴더 기준이다
├── atoms/              팀 atom — §1 과 같은 머리말. 하위 폴더 가능(_ 로 시작하는 폴더는 뺀다)
├── shared/             공통 규칙(커밋 · 작업 흐름 · 용어) — 주입하지 않고 필요할 때 읽는다
├── _template/          새 팀원 틀(context.md · notes.md)
└── <이름>/             팀원별 공간 — context.md(협업 스타일) · notes.md(메모)
```

**팀 atom** — §1 과 같은 꼴입니다. 다른 점은 셋입니다.

| | 개인 atom | 팀 atom |
|---|---|---|
| `scope` | `개인`(또는 공통) | `팀` |
| 새로 만들 때 기본 점수 | 50 | 60 — 상시 규칙(100)보다는 낮게 둔다 |
| `related` 가 가리켜도 되는 것 | 개인 · 팀 atom | **팀 atom 만**(팀원 PC 에 내 개인 atom 은 없다) |

**폴더 찾기** — 도구 · 훅이 같은 순서로 찾습니다: ① `HARNESS_TEAM_DIR`(값이 `off` 면 끈다) ② 열린 폴더(`CLAUDE_PROJECT_DIR` · `GEMINI_PROJECT_DIR`)의 `team_memory/` ③ 현재 폴더의 `team_memory/`. 키트 안의 예시는 찾지 않습니다 — 선택 기능이라 처음부터 꺼져 있어야 해서입니다(2026-12-14 외부 리뷰: 빈 개인 프로젝트에서 가상 팀원 문구와 예시 팀 규칙이 떴다). 키트 안에서 예시를 시험만 하려면 `HARNESS_TEAM_DIR=examples/team_memory`.

**주입** — `inject_memory.py` 가 개인 주입 목록과 팀 주입 목록을 함께 읽고 점수 순으로 최대 3개를 넣습니다. 팀 것은 `[JIT Inject] [팀] <이름>` 으로 표시됩니다. 둘 중 하나만 있어도 돕니다.

**사람 특정** — 세션 시작 훅 `team_line.py` 가 ① `HARNESS_TEAM_MEMBER` ② 열린 폴더 경로에 `users.md` 의 「작업 폴더 단서」가 든 줄이 딱 하나일 때 그 사람으로 정하고, `<이름>/context.md` 를 넣습니다. 맞는 줄이 없거나 둘 이상이면 「추측하지 말고 묻는다」 한 줄만 넣습니다.

**두 원칙** — `shared/` · `atoms/` 는 회고에서 합의한 뒤에만 고칩니다. 다른 팀원의 폴더는 읽기만 합니다. 개인 규칙을 팀으로 올리는 길은 회고 스킬 승격 게이트 7번입니다.

검사 — `lint_frontmatter.py` 가 팀 atom 도 §1 규칙으로 보고, 팀 안 이름 겹침(`[DUP]`) · 팀 → 개인 `related`(`[REL]`)를 오류로, 개인 · 팀 같은 이름(`[SCOPE]`)을 알림으로 냅니다. `jit_check.py` 7번은 팀 주입 목록의 깨진 경로 · 빠진 팀 atom · 깨진 정규식과, 개인 · 팀을 합쳐도 상시 규칙이 주입 자리 안에 드는지를 봅니다.
