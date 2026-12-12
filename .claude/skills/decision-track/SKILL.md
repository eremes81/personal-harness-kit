---
name: decision-track
description: 결정을 decision_id·owner·rationale 카드로 박제하고, grep 한 줄로 "이 결정을 바꾸면 어디가 흔들리나"를 역추적합니다. "전에 이거 결정했었나"를 못 찾아 재논의하거나, 결정 근거·책임자가 회의록 한 줄로만 남았거나, 한 결정의 파급 범위를 사람 기억에 의존할 때 사용하세요.
type: skill
---

# Decision Track

결정 한 건을 `decision_id`·`owner`·`rationale`을 갖춘 카드로 기록하고, 카드끼리
ID로 연결해 그래프를 만들고, 영향이 어디까지 번지는지를 grep으로 역추적하는 범용
도구. 게임·특정 회사에 묶이지 않는다. 마케팅 채널 종료, 인사 정책, 아키텍처 선택,
공급사 변경 등 "6개월 뒤 왜 그랬는지 답해야 하는" 모든 조직 결정에 그대로 쓴다.

**출처**: 책 챕터 「의사결정 추적 시스템」의 절차·프롬프트를 일반 직무용으로 추출.

**다른 스킬과의 경계 (기능 중복 없음)**:
- `meeting-to-decisions`는 *회의록에서 결정·owner·근거를 뽑아내는* 추출 단계다(입력 측).
- 이 스킬은 *그 결정 하나하나에 `decision_id`라는 영구 주소를 박고, ID로 영향을
  역추적하는* 보관·추적 단계다(저장 측). 둘은 파이프로 이어진다:
  **회의록 → `meeting-to-decisions`(추출) → `decision-track new`(카드 박제) →
  `decision-track trace`(영향 역추적).**
- 산출물 검증 게이트는 `verify-gate`, PII 스캔은 별도 스킬이 담당한다.

## 언제 쓰나

- 회의에서 "이거 작년에 결정했던 거랑 충돌 아닌가요? 그때 왜 그렇게 갔죠?"가 나오는데
  아무도 근거를 못 찾을 때 → 카드의 `rationale`이 답한다.
- 어떤 상수·정책·문서를 바꾸려는데 "이걸 건드리면 어디가 흔들리지?"를 알아야 할 때
  → `trace`가 참조 지점을 전부 찾아 영향 지도를 준다.
- 새 결정을 내리기 전 같은 주제의 과거 결정을 먼저 확인하고 싶을 때 → `find`.
- 신규 팀원이 "왜 지금 이 모양인가"를 사람 붙잡고 묻는 대신 결정 이력을 스스로 읽게
  하고 싶을 때 → 카드 폴더 + `_index.json`이 학습 자산이 된다.

## 의존성

```bash
# 필수: 없음 (파이썬 표준 라이브러리만으로 동작)
# 선택(권장): pip install pyyaml   # 색인 집계 시 카드 파싱이 더 견고해짐
```

- `ripgrep(rg)`가 PATH에 있으면 검색에 사용하고, 없으면 표준 라이브러리로 자동
  fallback한다(출력의 `engine=` 표시로 확인). 어느 쪽이든 결과는 동일하다.

## 카드 스키마 — 척추 3칸 + 배선

| 칸 | 역할 |
|---|---|
| `decision_id` | 결정에 주는 **영구 주소**. 형식 `D{YYYY}_Q{n}_{seq}`(예: `D2026_Q2_017`) |
| `owner` | "누가 이 결정을 책임지는가"를 못박는다 |
| `rationale` | 6개월 뒤 "왜 그랬지?"에 답하는 근거 |

위 3칸 + `title`·`status`가 **필수 5칸**이다. 12칸을 전부 강제하면 사람들이 카드
작성 자체를 회피하므로, 회의 직후엔 필수 5칸만 채우고 나머지 7칸(`scope`·
`affected_files`·`affected_atoms`·`related_decisions` 등)은 구현 단계에서 채운다.
`related_decisions`의 `supersedes`(대체한 과거 결정)·`relates_to`(관련 결정)가
결정 그래프의 간선이 된다.

## 단계별 절차

### 1) 새 결정 전, 과거 결정을 먼저 검색

```bash
python ~/.claude/skills/decision-track/decision_track.py find "재택 근무" --dir ./decisions
```

매칭이 나오면 새 결정이 그것과 충돌/중복인지부터 판단한다. 이것이 "전에 결정했었나"
재논의를 없애는 핵심 습관이다.

### 2) 결정 카드 생성 (필수 5칸)

```bash
python ~/.claude/skills/decision-track/decision_track.py new \
  --dir ./decisions \
  --title "재택 주 2일로 통일" \
  --owner "인사팀장" \
  --rationale "생산성 데이터·직원 설문 누적"
# --id 생략 시 D{YYYY}_Q{n}_{seq}로 자동 부여(같은 분기 순번 자동 증가)
```

생성된 `.yaml`을 열어 선택 7칸을 채운다. 특히 대체된 과거 정책이 있으면
`related_decisions`에 `supersedes: D....`를 적어 그래프를 잇는다.

### 3) (회의록에서 시작한다면) 먼저 추출 → 그다음 카드

회의록 한 덩어리에서 결정·owner·근거를 뽑는 일은 `meeting-to-decisions` 스킬이
담당한다(중복 회피). 그 출력의 결정마다 2)의 `new`로 카드를 만든 뒤, 선택 7칸을
채울 때 아래 한 가지 원칙만 지킨다.

> **ID·영향 항목은 추측 금지.** `affected_atoms`·`affected_files`·
> `related_decisions`의 ID는 한 글자만 틀려도 뒤따르는 `trace`(grep)가 전부
> 빗나간다. 모르면 `[확인 필요]`로 두고, 사람이 색인·실제 파일과 대조해 실명을
> 확정한 뒤에만 플래그를 뗀다. AI는 후보 탐색, 사람은 채택 — 둘이 섞이면 틀린
> ID가 그래프 전체를 오염시킨다.

### 4) 영향 역추적 (grep 한 줄)

카드와 결정이 ID로 묶여 있으면 "이걸 바꾸면 어디가 흔들리나"는 한 줄로 답이 나온다.

```bash
python ~/.claude/skills/decision-track/decision_track.py trace "D2026_Q2_017" \
  --roots ./decisions ./docs ./wiki --ext yaml,md
# 또는 rg를 직접:  rg "D2026_Q2_017" --type md --type yaml -l
```

출력된 참조 지점 목록이 곧 영향 지도다. 다른 결정 카드가 같은 ID를 인용하고
있다는 사실(파생·변종)은 사람 기억으로는 놓치기 쉽지만 grep은 놓치지 않는다.

### 5) 색인 갱신

```bash
python ~/.claude/skills/decision-track/decision_track.py index --dir ./decisions
# -> _index.json: count / by_status(active·superseded·deprecated) / by_quarter
```

## 검증 / 주의

- **ID 정확성이 생명선이다.** `trace` 결과가 0건이면 ID 오타부터 의심한다 —
  실제로 영향이 없어서가 아니라 ID가 틀려서일 때가 많다. 색인에서 실명을 먼저 확인.
- **카드와 실제 영향의 교차 검증.** 카드의 `affected_files`와 `trace` 결과가
  일치하는지 대조한다. 어긋나면 카드가 낡았거나 ID가 틀렸다는 신호다.
- **추측 플래그 제거는 사람이.** LLM이 단 `[확인 필요]`·`[MISSING]`을 색인과
  대조해 실명으로 바꾼 뒤에만 떼어낸다.
- **비가역 게이트.** 카드 초안~검토까지는 가역(고치거나 버려도 비용 0)이지만,
  결정이 실제로 시행·전파된 뒤는 되돌리기 비용이 급증한다. 책임자 검토는
  시행 전에 끝내야 한다.
- **정직성**: 이 스킬은 결정 보관·검색만 한다. 도입 효과를 숫자로 약속하지 않는다 —
  효과는 당신의 환경에서 당신이 측정한다.

## 1인 축소판 (도구·인프라 없이)

폴더도 YAML도 부담스러우면, 결정 한 건을 마크다운 한 줄로 `decisions.md`에 쌓는다.

```
- [D17] 재택 주 2일 통일 (owner: 인사팀장, 근거: 생산성 데이터, 대체: D08)
```

새 결정 전에 `python decision_track.py find "재택" --dir . --ext md`(또는
편집기 Ctrl+F)로 과거 결정을 먼저 검색한다. 카드도 그래프도 없지만 "전에
결정했었나"는 이 한 줄 습관으로 해결된다. 결정이 수백 건 쌓여 한 문서로
검색이 버거워질 때 비로소 YAML 카드 + `_index.json`으로 승격하면 된다.
