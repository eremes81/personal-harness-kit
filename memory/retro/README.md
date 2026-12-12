# 회고 시스템 (Retro)

## 구조

```
retro/
├── daily/              # 일간 회고  YYYY-MM-DD.md
│   └── 2026-01-05.md
├── weekly/             # 주간 회고  YYYY-Www.md (ISO 주차)
│   └── 2026-W02.md
├── 2026-01.md          # 월간 회고  YYYY-MM.md (월말에 생성)
└── README.md           # 이 파일
```

## 흐름

```
일간 (daily) → 주간 (weekly) → 월간 (monthly)
```

1. **일간**: 세션을 닫을 때 그날 한 일 · 결정 · 근거 · 착오를 적는다(`session-end` 1단계).
2. **주간**: 주가 끝나면 그 주 daily 를 모아 반복되는 패턴을 찾는다.
3. **월간**: 월말에 weekly 를 모아 규칙으로 올릴 교훈만 남긴다.

`retro_check.py`(SessionStart 훅)가 가장 최근 회고 날짜를 보고, 7일 넘게 비었으면 세션 시작 때 한 줄 알린다.

## 일간 회고 양식

머리말:

```yaml
---
name: YYYY-MM-DD
description: YYYY-MM-DD 일간 회고 — 한 줄 요약
metadata:
  node_type: memory
  type: project
  originSessionId: <세션 ID>
---
```

본문 절(모두 둔다, 비면 「없음」):

1. 작업 — 표
2. 결정 — D1 · D2 … 결정 ID + 한 줄
3. 결정의 근거
- 판단 착오와 교정(번호 없는 절)
4. self-improving — 만들 스킬 / 개선한 스킬(적용 결과) / 만들 atom / 개선할 atom / 경제성 재평가
5. 다음 회고에서 측정할 것
6. 운영 관찰 — JIT 매칭 · 훅 동작 등
7. 다음 세션 첫 작업

같은 날 세션이 여럿이면 `## <역할> (세션 ID 앞 8자리) — 시각` 절로 나눠 한 파일에 쌓는다. 새벽에 닫은 세션은 전날 파일에 적는다.

## 주간 회고 양식

- 이번 주 작업 요약
- 공통 패턴
- 누적 반복(지난 주간들과 대조해 몇 번째인지)
- 목표별 진행
- self-improving

## 승격 규칙

회고에서 두 번 이상 나온 교훈은 다음으로 올린다.

- **feedback atom** — 작업 규칙 · 금기
- **스킬** — 반복 절차(같은 작업을 세 번 이상 손으로 했으면 후보)
- 올린 뒤 회고에는 「→ 어디로 올렸다」 한 줄만 남긴다.

## 네이밍 규칙

| 유형 | 파일명 | 예시 |
|------|--------|------|
| 일간 | `daily/YYYY-MM-DD.md` | `daily/2026-01-05.md` |
| 주간 | `weekly/YYYY-Www.md` | `weekly/2026-W02.md` |
| 월간 | `YYYY-MM.md` | `2026-01.md` |
