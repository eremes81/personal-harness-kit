---
name: retro
description: 일간·주간·월간 회고를 쓰고, 회고에서 같은 발견이 3회 이상 나오면 pending atom 후보로 검토하고, 실제 사용에서 유용했음을 확인한 뒤 정식 atom(주입 목록 등록)으로 올린다. 「회고 써」「주간 회고」「월간 회고」「스킬 후보 뽑아」「atom 승격」 류 요청에 진입. 세션을 닫는 맥락이면 session-end 가 이 스킬의 일간 절차를 부른다.
---

# retro — 회고와 atom 승격

회고가 이 하네스의 자가 개선 장치다. 일간 → 주간 → 월간으로 올라가며 반복을 찾고, 검증된 반복만 atom 으로 굳힌다.
머리말 구조는 `SCHEMA.md` 2절, 저장 폴더는 메모리 폴더의 `retro/`(키트를 열었으면 `memory/retro/`).

| 요청 | 하는 일 | 저장 |
|---|---|---|
| `retro` · `retro daily` | 오늘 일간 회고 | `retro/daily/YYYY-MM-DD.md` |
| `retro weekly` | 이번 주 daily 취합 | `retro/weekly/YYYY-Www.md` |
| `retro monthly` | 이번 달 weekly · daily 종합 | `retro/YYYY-MM.md` |
| `retro skills` | 최근 회고에서 스킬 후보 추출 | (제안만) |
| `retro promote` | pending atom 판정(승격 · 폐기 · 보류) | atom · 주입 목록 |

> 세션 역할을 쓰면(`memory/rnr.md`) 집필 · 단발 세션은 그 날짜 daily 의 **자기 절만** 쓰고, 「최근 일간」 색인 · 주간 · 월간은 허브 세션이 쓴다.

## 1. 일간

1. 오늘 한 일을 모은다.
   - `python tools/extract_session_digest.py YYYY-MM-DD` — 그날 대화 기록(Claude Code)에서 사용자 발화 · 작업 요지와 **수신함**(`tools/retro_inbox.py` 로 넣은 줄)을 한 장으로 뽑는다. 아래 코드는 같은 일을 하는 최소판이다.
   - 다른 도구는 이번 대화 내용으로 쓴다.
2. 그 날짜 파일이 없으면 새로 쓰고, 있으면 **덮어쓰지 말고 절을 덧붙인다.**
3. 본문 절:
   1. 오늘 작업(표)
   2. 결정(D1 · D2 …)
   3. 결정의 근거
   4. 판단 착오와 교정
   5. self-improving: 만들 스킬 / 개선한 스킬(적용 결과) / 만들 atom / 개선할 atom
   6. 반복 발견: 「이거 또 했네」 한 줄. 비어도 된다
   7. 다음 세션 첫 작업
4. 머리말 `description` 은 MEMORY.md 「최근 일간」으로 올라갈 한 줄로 쓴다.
5. **스킬 자동 개선**: 회고에서 이번에 쓴 스킬에 없던 규칙 · 함정이 나오면, 후보로 적고 끝내지 않고 그 자리에서 SKILL.md 를 고친다. 순서는 `session-end` 3-A 를 따른다(고치기 직전 다시 읽기 · 기존 규칙 보존 · 근거 날짜 · 머리말 확인).

```python
import json, glob, os, sys
from datetime import datetime
sys.stdout.reconfigure(encoding="utf-8")
key = os.environ.get("CLAUDE_MEMORY_PROJECT_KEY", "<프로젝트 키>")
today = datetime.now().strftime("%Y-%m-%d")
for f in sorted(glob.glob(os.path.expanduser(f"~/.claude/projects/{key}/*.jsonl"))):
    if datetime.fromtimestamp(os.path.getmtime(f)).strftime("%Y-%m-%d") != today:
        continue
    for line in open(f, encoding="utf-8"):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if o.get("type") == "user" and isinstance(o.get("message", {}).get("content"), str):
            print("[USER]", o["message"]["content"][:200])
```

## 2. 주간

1. 그 주 `retro/daily/` 를 모두 읽는다.
2. 공통 패턴 · 반복 이슈 · 진행 추이를 뽑는다. 같은 발견이 **3회 이상** 나오면 pending 후보로 검토한다. 횟수만으로 정식 규칙으로 승격하지 않는다.
3. 스킬 후보가 두 번 넘게 나오면 스킬을 만들자고 제안한다.
4. `python tools/atom_autoscore.py` 리포트(Hot · Warm · Cold)를 붙인다. 회고에 다시 나오는 atom 이 위로 오는지 본다.
5. `python tools/rule_report.py --days 7` 로 다시 볼 날짜가 된 규칙과 충돌 후보를 본다. 한 번도 안 들어간 규칙은 한 주로 판단하지 말고 월간에 `--days 90` 으로 본다. 고치거나 빼는 것은 사람이 정한다.

## 3. 월간

1. 그 달 weekly + daily 를 읽는다.
2. 핵심 교훈 · 작업 규모 · 패턴 변화를 종합한다.
3. 검증된 패턴은 atom 으로 올리거나(4절) 상시 규칙(`CLAUDE.md`)에 올리자고 제안한다.
4. `python tools/atom_autoscore.py --apply` 로 주입 목록의 점수를 반영한다.

## 4. 승격 게이트 — 반복 발견 → pending → 측정 → 정식 atom

1. **발견(일간)**: 「반복 발견」에 한 줄. 판단 없이 흔적만 남긴다. 의무가 아니다. 비어도 된다.
2. **패턴 확인(주간)**: 같은 발견이 3회 이상 나온 경우에만 후보로 검토한다.
3. **pending 만들기**:
   ```
   python tools/new_atom.py feedback pending-<이름> "<규칙 한 줄>" --keywords "<맥락 키워드>" --pending
   ```
   - `status: pending` 이라 주입되지 않는다.
   - 사람이 세 가지를 확인한다.
     1. atom 하나가 책임 하나만 지는가
     2. 키워드가 그 맥락에만 맞는가
     3. 같은 발견이 실제로 3회 이상 나왔는가
4. **운영 검증(1~4주)**: 실제 작업에서 그 규칙이 쓸모 있었는지 회고에 적는다. 그 이름이 회고에 몇 번 나왔는지 센다(`grep -rc "pending-<이름>" memory/retro`).
5. **판정(`retro promote`)**: `memory/pending-*.md` 를 모두 모아 1주 넘은 것만 판정한다.
   - **승격**: 실제로 쓸모 있었다.
     1. 파일 이름에서 `pending-` 를 떼고, 머리말 `name` 도 바꾼다.
     2. `status` 를 지운다.
     3. `jit:` 블록(regex · score)을 넣는다.
     4. `python tools/build_manifest.py` → `python tools/lint_frontmatter.py` → `python tools/jit_check.py` 를 실행한다.
     5. MEMORY.md 색인 줄의 「(승격 대기)」를 뗀다.
   - **폐기**: 한 번도 안 맞았다. 파일을 지우고, 회고에 폐기 사유를 한 줄 남긴다.
   - **보류**: 경계에 있거나 아직 짧다. 다음 주에 다시 본다.
   - 판정 결과는 그 주 주간 회고의 「atom 후보」 표에 승격 N · 폐기 N · 보류 N 으로 남긴다.
6. **루프**: 다음 세션에서 키워드가 나오면 주입 훅이 그 atom 을 먼저 넣는다. 그 사용이 또 새 반복을 드러내면 1로 돌아간다.
7. **팀으로 올리기(팀 메모리를 쓸 때만, SCHEMA.md §8)**: 승격한 개인 atom 이 다른 팀원에게도 쓸모 있다는 것이 확인되면, 팀 회고에서 합의한 뒤에만 팀 atom 으로 올린다.
   ```
   python tools/new_atom.py <type> <이름> "<규칙 한 줄>" --regex "<조건>" --team   # team_memory/atoms/ · 범위 팀 · 점수 60
   python tools/build_manifest.py → python tools/lint_frontmatter.py → python tools/jit_check.py
   ```
   - 팀 atom 의 `related` 는 팀 atom 만 가리킨다(팀원 PC 에 내 개인 atom 은 없다). 개인 atom 은 지우지 않고 팀 atom 을 가리키게 둔다.
   - 합의 없이 혼자 올리지 않는다. 공통 규칙(`team_memory/shared/`)도 같다.

**함정**
- **게이트 건너뛰기**: 직감을 곧바로 정식 atom 으로 만들면, 검증 안 된 규칙이 쌓여 아무도 규칙을 믿지 않게 된다.
- **폐기 안 함**: pending 이 쌓이기만 하면 부담만 는다. 폐기까지가 한 세트다.
- **지어내기**: 키워드 · 근거를 추측으로 채우지 않는다. 빈칸은 비운 채 둔다.
- **의무화**: 「반복 발견」을 강제하면 가짜 패턴을 짜낸다.

**1인 축소판**(주입 훅을 안 쓸 때): 「반복 발견」이 세 번 쌓이면 규칙 한 문장을 `MEMORY.md` 에 올린다. 색인은 세션마다 읽히므로 최소 루프가 닫힌다.

### 이미 승격한 규칙의 재검토

- 관련 없는 요청에 끼어들거나 최신 정본과 충돌한 규칙은, 실제 입력과 주입된 atom을 한 쌍으로 남겨 재검토한다. 점수만 낮추지 말고 적용 범위나 유효 조건이 틀렸는지 먼저 본다.
- 폐기·교체는 사용자와 판정한다. 옛 파일과 사유는 활성 메모리 밖에 보관하고, `MEMORY.md`의 활성 링크를 정리한 뒤 `build_manifest.py`로 목록을 다시 만든다. 원본만 옮기면 목록이 자동 갱신되지는 않는다.
- 수정 뒤에는 원래 적용되어야 할 요청과 잘못 끼어들었던 요청을 둘 다 재실행한다. `--check`는 목록 일치만 검증한다. 적용 여부는 실제 훅 출력으로, 답변 품질은 결과 대조로 확인한다. [공개 재현 예제](../../../examples/rule-lifecycle/README.md)

## 5. 스킬 후보(`retro skills`)

1. 최근 2주 daily + 최근 weekly 의 「만들 스킬」 칸을 모은다.
2. 두 번 넘게 나왔거나 범용성이 높은 것을 고른다.
3. `.claude/skills/<이름>/SKILL.md` 를 만들자고 제안한다.
