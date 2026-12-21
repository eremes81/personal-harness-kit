# 문서 목차

<!-- 자동 생성: python tools/doc_index.py — 손으로 고치지 않는다 -->

문서 4개. 위에서 아래로 갈수록 구체적입니다. 아래 레이어 문서는 바로 위 레이어 문서(parent)에서 나옵니다.

## L0 · 원칙 — 바뀌지 않는 것

| 문서 | 상태 | 갱신 | 위 문서 |
|---|---|---|---|
| [사이드 프로젝트 A — 바뀌지 않는 것](L0_vision.md) `L0_vision` | 확정 | 2026-01-05 | — |

## L1 · 기본 규칙 · 공식

| 문서 | 상태 | 갱신 | 위 문서 |
|---|---|---|---|
| [일정 공유 기본 규칙](L1_rules.md) `L1_rules` | 확정 | 2026-01-05 | L0_vision |

## L2 · 시스템 사양

| 문서 | 상태 | 갱신 | 위 문서 |
|---|---|---|---|
| [달력 화면 사양](L2_calendar.md) `L2_calendar` | 확정 | 2026-01-05 | L1_rules |

## L3 · 구현 상세

| 문서 | 상태 | 갱신 | 위 문서 |
|---|---|---|---|
| [달력 주간 보기 구현](L3_weekly_view.md) `L3_weekly_view` | 초안 | 2026-01-05 | L2_calendar |

## 위계도

굵은 화살표 = 위 문서(parent) → 아래 문서, 점선 = 근거로 삼는 문서(refs), 「대체」 점선 = 내린 문서 → 대신하는 문서, 점선 테두리 = 초안, 회색 = 내린 문서(대체됨 · 폐기).

```mermaid
flowchart TD
    subgraph L0["L0 · 원칙 — 바뀌지 않는 것"]
        d_L0_vision["사이드 프로젝트 A — 바뀌지 않는 것"]
    end
    subgraph L1["L1 · 기본 규칙 · 공식"]
        d_L1_rules["일정 공유 기본 규칙"]
    end
    subgraph L2["L2 · 시스템 사양"]
        d_L2_calendar["달력 화면 사양"]
    end
    subgraph L3["L3 · 구현 상세"]
        d_L3_weekly_view["달력 주간 보기 구현"]:::draft
    end
    d_L0_vision ==> d_L1_rules
    d_L1_rules ==> d_L2_calendar
    d_L0_vision -.-> d_L2_calendar
    d_L2_calendar ==> d_L3_weekly_view
    d_L1_rules -.-> d_L3_weekly_view
    classDef draft stroke-dasharray: 5 3
    classDef old fill:#eeeeee,color:#888888
```
