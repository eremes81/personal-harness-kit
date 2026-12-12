---
name: verify-gate
description: AI 출력을 결정·데이터·보고서에 반영하기 전에 3중 검증 게이트(자기검증→결정론 grep→사람)로 거른다. AI가 만든 요약·결정 카드·분류·추출 결과에 지어낸 인용·수치·ID·날짜가 섞였는지 원본과 대조할 때 사용하세요. 게이트가 터져도 작업 흐름은 안 막힌다(exit 0).
type: skill
---

# Verify Gate

AI 출력(요약·결정 카드·분류·추출)이 결정 기록·데이터·보고서에 닿기 전에 거치는 **3중 검증 게이트**.
환각은 0이 안 되므로 없애는 대신 *통과시키기 전에 잡는다*는 원리.

```
원본 ─▶ AI 1차 생성 ─▶ ① 자기검증 ─▶ ② 결정론 grep ─▶ ③ 사람 ─▶ 반영
       (요약/카드/분류)   원본 대조      수치·ID·날짜    뉘앙스·맥락
                         [생성]/[누락]   글자단위 대조
```

- **① 자기검증**: AI가 자기 출력을 원본과 한 항목씩 대조해 *추가한 내용*을 스스로 신고하게 한다(프롬프트).
- **② 결정론 게이트**: 수치·ID·날짜·인용처럼 원본과 글자 단위로 같아야 하는 값을 코드로 grep 대조한다(파이썬 표준).
- **③ 사람 게이트**: 자동이 못 잡는 뉘앙스·톤·맥락 어긋남을 사람이 본다.

각 단이 잡는 게 다르므로 어느 한 단만 켜면 나머지가 막던 자리로 사고가 샌다.

**출처**: 책 22.2 「환각을 검증 게이트로 막는다」의 워크플로를 범용화. 특정 도메인에 묶이지 않음.

## 언제 쓰나

- 원본이 존재하는데 AI가 그걸 재서술하는 작업: 회의록 요약, 계약서·논문 발췌, 보고서 정리, 긴 문서 → 결정/액션 추출.
- AI가 구조화한 결과에 **인용·수치·ID·날짜·고유명사**가 들어가는데, 그게 원본과 정확히 같아야 할 때.
- 그 출력이 결정 기록·데이터 시트·대외 보고처럼 *틀리면 사고가 되는 곳*으로 흘러갈 때.

쓰지 않아도 되는 경우: 정답이 없는 순수 창작(플레이버 텍스트·아이디어 발산)은 환각 개념이 약해 톤 검수만으로 충분하다. 수치 **계산**은 게이트가 아니라 애초에 AI에 안 맡기고 코드/수식에 넘긴다.

## 의존성

```bash
# 없음 — 파이썬 표준 라이브러리만 사용 (3.8+)
```

선택: 원본/출력이 PDF·docx면 텍스트로 먼저 추출해 둔다(`pip install pdfplumber python-docx`). 이 스킬 자체는 plain text/markdown만 받는다.

## 단계별 절차

### 단계 0 — 원본을 먼저 확보한다

검증의 기준점은 원본이다. AI가 "기억"으로 요약하게 두면 대조할 게 없어진다. 요약·추출 대상 원본을 먼저 입력에 넣고, 파일로도 저장해 둔다(②번 게이트가 읽는다).

### 단계 1 — 1차 생성 프롬프트 (생성 금지 규칙 포함)

```
첨부한 원본을 [요약/결정 카드/분류표]로 정리하라.

규칙:
1) 양식: [항목 | 결론 | 상태(확정/잠정/보류/미정) | 근거]   ← 작업에 맞게 조정
2) 원본에 없는 정보는 생성 금지. 수치·날짜·고유명사·ID를 추측하지 말 것.
3) 결론이 안 난 항목은 상태를 '미정'으로 두고 임의 결론을 만들지 말 것.

출력 형식: 표만. 해설 금지.
```

### 단계 2 — ① 자기검증 게이트 (핵심 한 수)

1차 출력을 그대로 받지 말고, 원본과 한 항목씩 대조하는 자기검증을 **강제**한다.

```
방금 만든 결과를, 첨부한 원본과 한 항목씩 대조하라.

각 행의 모든 필드(결론·상태·근거·수치·날짜·이름·ID)에 대해:
- 원본에 직접 적힌 내용인가? → [일치]
- 원본에 없는데 네가 추가한 내용인가? → [생성]으로 표시하고 출처가 없음을 명시
- 원본에 있는데 결과에서 빠진 항목이 있는가? → [누락]으로 보고

원본에 근거가 없는 [생성] 필드는 전부 '미정'으로 되돌려라.
대조 결과를 필드별로 먼저 보여주고, 그다음 교정된 최종 표를 출력하라.
```

이 단계에서 AI는 "이 값은 제가 추가한 값입니다"라고 자백하며 [생성]을 미정으로 되돌리고, 사람도 놓친 [누락]까지 잡는다. 다만 만능이 아니다 — AI가 원본을 오독하면 잘못된 대조도 자신 있게 낸다. 그래서 자기검증은 *첫 단*이고 단계 3이 받친다.

### 단계 3 — ② 결정론 게이트 (코드로 grep 대조)

수치·ID·날짜·인용처럼 글자 단위로 같아야 하는 값만 골라, AI 말고 코드로 원본 대조한다. 아래 스크립트를 그대로 쓴다.

```bash
# 교정된 최종 표에서 검증할 값을 한 줄에 하나씩 claims.txt에 적는다
# (예: 12초 / 50% / 2026-04-15 / DEC-0042 / 김부장)
python ~/.claude/skills/verify-gate/grep_gate.py --source original.md --claims claims.txt
```

또는 추출 없이 직접 값을 넘긴다.

```bash
python ~/.claude/skills/verify-gate/grep_gate.py --source original.md "12초" "50%" "2026-04-15" "DEC-0042"
```

출력은 각 값이 원본에 **있으면 PASS, 없으면 FAIL(=AI가 지어냈을 가능성)**. FAIL이 하나라도 있으면 단계 1로 돌려보내 원본 값으로 교정하게 한다. 게이트가 자체 오류(파일 못 읽음 등)로 못 돌면 PASS도 FAIL도 아닌 **REVIEW(미검증 — 사람 확인)**으로 떨어진다. 절대 미검증을 자동 통과시키지 않는다.

### 단계 4 — ③ 사람 게이트

①②를 통과해도 "값은 맞는데 맥락이 어긋난" 경우는 사람이 본다: 의역으로 뉘앙스가 뒤집혔는지, 조건절이 빠졌는지, 톤이 부적절한지. 승인하면 반영, 반려하면 단계 1로.

## 복붙 코드 — grep_gate.py

`~/.claude/skills/verify-gate/grep_gate.py`로 저장(스킬 설치 시 함께 둠). 파이썬 표준 라이브러리만 사용.

```python
#!/usr/bin/env python3
"""verify-gate ② 결정론 게이트.
AI 출력에서 뽑은 값(수치·ID·날짜·인용)이 원본에 글자 단위로 실재하는지 grep 대조.
설계 원칙: 게이트가 터져도 흐름을 막지 않는다.
  - 값이 원본에 없음 = FAIL (AI가 지어냈을 가능성 → 사람에게 신호)
  - 게이트 자체 오류(파일 못 읽음 등) = REVIEW (미검증, 사람 확인) — 자동 통과 금지
  - 프로세스 exit code는 항상 0 (파이프라인을 멈추지 않음)
종료 신호는 stdout의 요약 줄로 전달한다(PASS/FAIL/REVIEW 카운트).
"""
import argparse
import re
import sys
import unicodedata


def normalize(text: str) -> str:
    """전각/반각·유니코드 호환문자·공백 차이를 흡수한 비교용 정규화."""
    text = unicodedata.normalize("NFKC", text)
    text = text.replace(" ", " ")          # non-breaking space
    text = re.sub(r"\s+", " ", text)            # 연속 공백 1칸
    return text.strip()


def load_source(path: str) -> str:
    # 인코딩이 흔들려도 죽지 않게 errors="replace"
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def load_claims(path: str) -> list[str]:
    out = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            v = line.strip()
            if v and not v.startswith("#"):
                out.append(v)
    return out


def check(value: str, source_norm: str) -> bool:
    return normalize(value) in source_norm


def main() -> int:
    ap = argparse.ArgumentParser(description="verify-gate deterministic grep gate")
    ap.add_argument("--source", required=True, help="원본 텍스트/마크다운 파일")
    ap.add_argument("--claims", help="검증할 값 파일(한 줄에 하나, # 주석 허용)")
    ap.add_argument("values", nargs="*", help="검증할 값들(직접 인자)")
    args = ap.parse_args()

    # --- 게이트 자체가 터지면 REVIEW로 (자동 통과 금지, 흐름은 안 막음) ---
    try:
        source_norm = normalize(load_source(args.source))
    except Exception as e:
        print(f"REVIEW  게이트 실패: 원본을 읽지 못함 ({e}) → 사람 확인 필요")
        print("RESULT pass=0 fail=0 review=ALL  (미검증 — 자동 통과 금지)")
        return 0   # 흐름은 막지 않는다

    claims = list(args.values)
    if args.claims:
        try:
            claims += load_claims(args.claims)
        except Exception as e:
            print(f"REVIEW  게이트 실패: claims 파일을 읽지 못함 ({e}) → 사람 확인")
            print("RESULT pass=0 fail=0 review=ALL")
            return 0

    if not claims:
        print("REVIEW  검증할 값이 없음 → 사람 확인")
        print("RESULT pass=0 fail=0 review=ALL")
        return 0

    n_pass = n_fail = 0
    for v in claims:
        if check(v, source_norm):
            print(f"PASS    {v!r}  원본에 실재")
            n_pass += 1
        else:
            print(f"FAIL    {v!r}  원본에 없음 — AI가 추가했을 가능성, 단계1로 교정")
            n_fail += 1

    verdict = "ALL PASS" if n_fail == 0 else f"{n_fail}건 FAIL → 재요청"
    print(f"RESULT pass={n_pass} fail={n_fail} review=0  ({verdict})")
    return 0   # FAIL이 있어도 exit 0: 신호는 stdout으로, 흐름은 사람이 통제


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        # 마지막 그물: 어떤 예외든 흐름을 막지 않는다
        print(f"REVIEW  게이트 예외: {e} → 사람 확인")
        print("RESULT pass=0 fail=0 review=ALL")
        sys.exit(0)
```

## 안전 설계 — 게이트는 실패해도 흐름을 막지 않는다

자동화 파이프라인에 게이트를 넣을 때 가장 흔한 사고는 *게이트 자체가 터지면 전체 작업이 멈추게* 만드는 것이다. 그러면 팀은 곧 "그 검증 끄자"고 한다. 그래서 이 게이트는 두 가지를 동시에 만족한다.

- **게이트가 죽어도 파이프라인은 안 멈춘다**: 어떤 예외든 잡아서 `exit 0`. (위 코드의 `try/except: REVIEW`)
- **게이트가 죽어도 미검증 출력을 자동 승인하지 않는다**: 못 돈 항목은 PASS가 아니라 **REVIEW(미검증 — 사람 확인)**으로 사람 단(③)에 넘긴다.

"게이트 실패 ≠ 콘텐츠 승인"을 분리하는 것이 핵심이다. 안전한 기본값은 "조용히 사람에게 넘김".

## 검증 (스킬이 제대로 도는지 자가 확인)

```bash
# 원본에 있는 값은 PASS, 없는 값은 FAIL이 나와야 한다
printf '쿨타임 8초를 12초로 상향. 회의일 2026-04-15.' > /tmp/src.md
python ~/.claude/skills/verify-gate/grep_gate.py --source /tmp/src.md "12초" "2026-04-15" "3초"
# 기대: 12초 PASS, 2026-04-15 PASS, 3초 FAIL, RESULT ...fail=1

# 원본이 없으면 REVIEW로 떨어지고 exit 0 이어야 한다
python ~/.claude/skills/verify-gate/grep_gate.py --source /tmp/없는파일.md "아무거나"; echo "exit=$?"
# 기대: REVIEW ... , exit=0
```

## 주의

- **수치 계산은 게이트 대상이 아니다.** 곱셈·확률·합계는 애초에 AI에 안 시키고 코드/수식에 넘긴다. 게이트는 *원본에 이미 있는 값*의 대조용이다.
- **②는 글자 단위 대조다.** AI가 "12초"를 "12 초"·"12sec"로 의역하면 FAIL이 날 수 있다. 정규화(NFKC·공백 흡수)로 흔한 차이는 잡지만, 표현이 바뀐 값은 단계 1 프롬프트에서 "원본 표기를 그대로 옮겨라"로 막거나 사람 단(③)이 본다.
- **자기검증(①)을 최종 판정으로 믿지 말 것.** AI가 원본을 오독하면 오판도 자신 있게 낸다. 짧은 원본은 ②(코드 grep)를 반드시 병행한다.
- **측정은 정직하게.** 이 게이트가 셀 수 있는 정직한 지표는 세 가지뿐이다 — ① [생성] 검출 건수, ② grep FAIL 건수, ③ 사람 반려 건수. "환각률 N% 감소" 같은 분모 없는 수치는 만들지 않는다.
- **혼자라면 ①만으로 시작**: 코드·파이프라인 없이 단계 2 프롬프트 한 줄만 붙여도 AI가 자기 환각을 신고하기 시작한다. 팀이면 ①+②를 기본 프롬프트/스크립트로 고정한다.

## 관련 기능 (중복 아님)

- `honest-prompt`은 **입력 단계** 도구다 — AI에게 일을 *시키기 전에* 프롬프트를 4슬롯으로 짠다. 이 스킬은 **출력 단계** 도구다 — AI가 *내놓은 뒤* 원본 대조·코드 grep·사람으로 거른다. 환각 주제는 겹치지만 동작 지점과 메커니즘이 다르다. 함께 쓰면 좋다(짜고 → 거른다).
- 민감정보 검출·익명화 도구(별도 스킬)는 값의 *진위* 대조와 무관하다.
