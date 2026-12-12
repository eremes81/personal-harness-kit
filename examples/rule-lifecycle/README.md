# 규칙은 언제 버리나? / When should a rule be retired?

[한국어 README](../../README.md) · [English README](../../README.en.md)

## 실제 공개 기록과 이 예제의 경계

이민수·조지희의 [《게임 기획 실무에서 바로 쓰는 AI·클로드 코드 활용법》](https://eremes81.github.io/game-design-ai-practice/) §3.1.4에는 스킬 데이터의 `effect_id`를 대조한 작업 기록이 실려 있습니다. 내보낸 데이터를 기준으로 검사한 첫 보고서는 패시브 스킬의 `effect_id: 0` 한 행을 확인 대상으로 올렸습니다. 기획자가 이 프로젝트에서 `0`은 ‘효과 없음’을 뜻하는 유효한 값이라고 바로잡아 규칙을 주자, 같은 입력을 다시 검사한 결과 (C) 빈 값·0 검사에서 **위반 1건 → 없음**으로 바뀌었습니다. 이것은 책에 공개된 한 행의 전후 결과입니다. 다른 검사 항목이나 이후 작업의 오류 감소까지 확인한 것은 아닙니다.

아래 실험은 그 공개 기록을 바탕으로 만든 **새 재현용 예제**입니다. 회사 데이터나 실제 회고를 복제한 것이 아닙니다. 실제 과거에 아래 이름의 규칙을 승격·폐기했다는 뜻도 아닙니다.

## 같은 두 요청으로 전후 비교

```sh
python examples/rule-lifecycle/replay.py
```

저장소 루트에서 실행합니다. 표준 라이브러리만 필요하고, 임시 폴더의 가상 메모리에 실제 매니페스트 빌더와 주입 훅을 실행합니다. 모델 호출, Git 동기화, 사용자 설정 변경은 없습니다.

| 단계 | 내보낸 데이터 검사 요청 | 용어집 번역 요청 |
|---|---|---|
| 기준선: 규칙 없음 | 안 들어옴 | 안 들어옴 |
| 후보: `pending` | 안 들어옴 | 안 들어옴 |
| 승격: `effect_id`라는 말만 일치 | 기존 규칙이 들어옴 | **기존 규칙이 불필요하게 들어옴** |
| 폐기 후: `[EXPORT-QA]`로 시작하고 같은 줄에 `effect_id`가 있어야 함 | 교체 규칙이 들어옴 | 안 들어옴 |

**폐기한 이유:** 같은 필드 이름이 등장했다고 같은 작업인 것은 아닙니다. 기존 규칙은 데이터 정합성 검사에는 유용하지만, 용어집 번역에도 검사 지침을 끼워 넣었습니다. 교체 규칙은 명시적인 QA 요청에만 들어오며, 현재 export와 스키마를 근거로 삼고 `null`과 의도적인 `0`을 구분하라고 합니다. `[EXPORT-QA]`는 이 예제의 호출 표지이지, 키트가 작업 의도를 자동으로 분류한다는 뜻은 아닙니다.

**폐기 절차:** 활성 메모리 경로에서 옛 규칙을 빼고, 주입되지 않는 곳에 원본과 폐기 사유를 남깁니다. `MEMORY.md`가 옛 규칙을 여전히 가리키면 활성 색인에서도 뺍니다. 목록을 다시 만들기 전에는 `build_manifest.py --check`가 어긋남을 잡고, 다시 만든 뒤에는 같은 두 요청에서 새 규칙만 올바르게 나오는지 확인합니다. 새 규칙까지 틀렸다면 곧장 넓은 옛 규칙으로 돌아가지 말고, 충돌한 입력과 기대 결과를 회고에 남긴 뒤 후보로 되돌립니다.

**검증한 범위:** 주입 동작 8건과 오래된 매니페스트 감지. 위 두 입력에서 불필요한 주입이 사라진 것은 검증했습니다. 모델이 규칙을 지키는 비율이나 실무 오류 감소율을 측정한 것은 아닙니다. 실제 채택 여부를 판단하려면 같은 자료로 만든 출력까지 대조해야 합니다.

## English summary

The published example in §3.1.4 of [*AI Workflow for Game Designers*](https://github.com/eremes81/game-design-ai-practice-en), by Minsoo Lee and Jihee Jo, checks skill references against exported data. After the designer explained that zero deliberately meant “no effect” on this project, the reported empty-or-zero violations on the same input went from one to none. This is a single published before/after result for that check, not a measured error reduction across later tasks. The replay above is a new synthetic fixture, not an account of a real promotion or retirement.

Run `python examples/rule-lifecycle/replay.py`. It uses the actual manifest builder and injection hook with temporary files; there are no model calls or Git sync. A pending rule stays out. Once active, a broad `effect_id` trigger injects on both export QA and glossary translation. Retiring it and requiring an explicit `[EXPORT-QA]` marker keeps the check on the intended request and out of the glossary request. The old rule and reason are retained outside active memory. The replay checks for a stale manifest before rebuilding and checks which rule reaches the context afterwards. It verifies selection on these inputs, not model compliance or real-world error reduction.
