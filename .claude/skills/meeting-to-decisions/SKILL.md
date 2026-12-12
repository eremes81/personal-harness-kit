---
name: meeting-to-decisions
description: 회의록(Markdown)에서 결정마다 decision·owner·rationale·follow_up 네 필드를 추출합니다. 주인(owner)이 비면 [MISSING]으로 신고하고 반려합니다. "회의록에서 결정 뽑아줘", "이 미팅 노트 결정사항 정리", "누가 무엇을 정했는지 추출" 같은 요청에 사용하세요. 파이썬 표준 라이브러리만 사용.
type: skill
---

# Meeting → Decisions

회의록 한 건에서 **결정(decision)·담당(owner)·근거(rationale)·후속(follow_up)** 네 필드를 뽑아내는 범용 도구. 핵심 규칙 하나: **주인 없는 결정은 결정이 아니다.** owner가 비면 조용히 넘기지 않고 `[MISSING]`을 찍어 작성자에게 반려한다.

회의록은 안건과 토론이 빽빽한데 "그래서 뭘 정했고 누가 책임지는가"는 문장 사이에 녹아 있다. 그 결과 며칠 뒤 "그거 누가 하기로 했었죠?"가 반복된다. 이 도구는 그 공백을 메운다.

**출처**: 「게임 기획자를 위한 AI 실무」 part17-meeting-notes ch2 (회의록 추출 파이프라인)의 절차를 일반 직무용으로 일반화. 책 스크립트는 골격(skeleton)이었고, 본 스킬의 `decision_parser.py`는 표준 라이브러리만으로 실제 실행되는 완성본이다.

## 의존성

없음. **파이썬 표준 라이브러리만 사용**한다(별도 `pip install` 불필요).

> LLM(Claude)에게 직접 추출시킬 수도 있다(아래 §B 프롬프트). 스크립트 방식은 회의록이 **표준 양식**을 따를 때 결정적·반복 가능하게 동작하고, 프롬프트 방식은 자유 형식 노트에 유연하다. 둘 다 owner 빈칸은 `[MISSING]`으로 신고한다는 규칙은 동일하다.

## 입력 회의록 양식

`meeting_template.md`를 복사해 쓰면 된다. 핵심은 frontmatter 4필드 + 섹션 4개 + 결정 슬롯 `D1:`/`D2:` 형식이다.

```markdown
---
type: meeting
date: 2026-06-14
category: planning
attendees: [홍길동, 김철수]
---
## 안건
- 안건 한 줄

## 결정
- D1: 무엇을 정했다. (소유자: 김철수) [근거: 왜 그렇게 정했나]
- D2: 무엇을 정했다.

## 액션 아이템
- @김철수: 무엇을 한다 (~06-20)

## 다음 회의
- 06-21 14:00
```

- 결정은 **한 문장**으로. 토론·근거는 `[근거: …]`로 분리한다.
- owner 라벨은 `소유자`/`담당`/`주인`/`owner`/`책임` 중 무엇이든 인식한다.
- `follow_up`은 `## 액션 아이템`에서 그 owner를 멘션한 줄을 자동으로 연결한다.

## 사용법 — A) 스크립트 (표준 양식)

```bash
# 1) 양식 검사: frontmatter 4필드·섹션 4개·결정 슬롯 형식이 맞는가
python ~/.claude/skills/meeting-to-decisions/decision_parser.py 회의록.md --lint

# 2) 결정 4필드 JSON 추출 (owner 빈칸은 [MISSING], 경고는 stderr)
python ~/.claude/skills/meeting-to-decisions/decision_parser.py 회의록.md

# 3) [MISSING]이 하나라도 있으면 종료코드 2 (커밋 훅·CI 게이트용)
python ~/.claude/skills/meeting-to-decisions/decision_parser.py 회의록.md --strict
```

한글이 깨져 보이면(Windows cp949 콘솔) 파일로 받으면 된다. JSON 자체는 UTF-8이다.

```bash
PYTHONIOENCODING=utf-8 python ~/.claude/skills/meeting-to-decisions/decision_parser.py 회의록.md > decisions.json
```

### 출력 형식

```json
[
  {
    "id": "D1",
    "decision": "보고서 표지 양식을 사내 표준 v2로 통일한다",
    "owner": "김철수",
    "rationale": "부서마다 표지가 달라 취합 시 혼선",
    "follow_up": "@김철수: 표준 v2 템플릿 공유 드라이브에 게시 (~06-20)",
    "source_meeting": "회의록.md",
    "category": "planning"
  },
  {
    "id": "D2",
    "decision": "주간 리뷰를 금요일 오후로 옮긴다",
    "owner": "[MISSING]",
    "rationale": "월요일 오전은 출장 충돌이 잦음",
    "follow_up": null,
    "source_meeting": "회의록.md",
    "category": "planning"
  }
]
```

stderr에는 `[WARN] owner=[MISSING]: D2 — 주인 없는 결정. pending 생성 보류, 작성자에게 반려.`가 찍힌다. **추측해서 owner를 채우지 않는다** — 비면 비었다고 신고한다. 마찬가지로 `rationale`/`follow_up`이 없으면 지어내지 않고 `null`로 둔다.

## 사용법 — B) 프롬프트 (자유 형식 노트)

양식이 잡히지 않은 회의록·붙여넣은 텍스트는 Claude에게 직접 시킨다. 이 프롬프트를 그대로 쓴다.

> 아래 회의록에서 **결정마다** 네 필드를 JSON 배열로 뽑아라: `decision`(무엇을 정했나, 한 문장) / `owner`(누가 책임지나) / `rationale`(왜) / `follow_up`(다음 행동). owner가 본문에 **명시되지 않은** 결정은 owner를 `"[MISSING]"`으로 표기하고, 응답 끝에 `[MISSING]`인 결정 id를 따로 모아 경고로 적어라. rationale·follow_up이 없으면 `null`로 두라. **본문에 없는 값을 추측해서 채우지 마라.** 단순 토론·정보 공유는 결정이 아니므로 제외하라.
>
> ```
> (회의록 본문 붙여넣기)
> ```

## 검증 — 사람이 손대는 곳

추출은 자동, 판단은 사람이 한다. 출력 JSON을 받으면:

1. **`[MISSING]`이 있으면** 그 결정은 후속 등록을 만들지 말고 **작성자에게 반려**한다. owner를 정해 다음 회의에서 다시 들여보낸다. (이 한 번의 반려가 "그거 누가 하기로?"를 막는다.)
2. **owner가 다 채워진 결정만** 정식 액션 트래커/문서로 승격한다.
3. (선택) 회의에서 자신 있게 정한 것도 일주일 운영하면 뒤집힌다. 바로 정식화하지 말고 **1주 묵힌 뒤** 주간 리뷰에서 승격·폐기·보류를 정하면 안전하다. 폐기할 땐 지우지 말고 "왜 뒤집혔는지" 한 줄을 남긴다 — 같은 안건을 다음에 또 시도하지 않게 막는 기록이다.

## 흔한 함정

| 패턴 | 처방 |
|---|---|
| 양식 검사를 권고로만 운영 | `--lint`를 커밋 전 훅/CI에 걸어 강제 (`--strict`는 [MISSING] 시 exit 2) |
| 결정 슬롯에 토론까지 한 문단으로 적음 | 결정은 한 문장, 근거는 `[근거: …]`로 분리해야 owner/근거가 깔끔히 잡힌다 |
| owner 빈칸을 그냥 통과 | `[MISSING]` 신고 + 반려가 이 도구의 핵심. 추측으로 채우지 말 것 |
| owner 라벨이 인식 안 됨 | `decision_parser.py`의 `OWNER_LABELS`에 팀이 쓰는 라벨을 추가 |
| 결정이 아닌 토론까지 추출됨 | 결정 슬롯(`- D1:`)에만 결정을 적고, 토론은 `## 안건`에 둔다 |

## 커스터마이즈

`decision_parser.py` 상단 상수만 고치면 조직 양식에 맞는다.

- `REQUIRED_FRONTMATTER` / `REQUIRED_SECTIONS`: 필수 frontmatter 키·섹션 헤더
- `OWNER_LABELS` / `RATIONALE_LABELS`: owner·근거를 표기하는 라벨(한/영 자유 추가)

## 파일

- `decision_parser.py`: 양식 검사(`--lint`) + 결정 4필드 추출 + `[MISSING]` 신고
- `meeting_template.md`: 표준 회의록 양식 템플릿(복사해서 사용)
