# docs/ — 레이어 문서 (가상 예시)

이 폴더에는 기획 · 설계 문서를 **레이어(위계)** 로 나눠 둡니다. 예시 문서 네 개는 `memory/project_sample.md` 의 가상 「사이드 프로젝트 A」를 따라 쓴 것입니다. 지우고 자기 문서로 채우면 됩니다.

| 레이어 | 무엇을 적나 | 예시 |
|---|---|---|
| `L0` | 바뀌지 않는 원칙 · 하지 않을 것 | [L0_vision](L0_vision.md) |
| `L1` | 기본 규칙 · 공식 · 값 | [L1_rules](L1_rules.md) |
| `L2` | 시스템 하나의 사양 | [L2_calendar](L2_calendar.md) |
| `L3` | 화면 · 기능 하나의 구현 상세 | [L3_weekly_view](L3_weekly_view.md) |
| `meta` | 문서 관리용(표준 · 안내) | — |

- 아래 레이어 문서는 바로 위 레이어 문서에서 나옵니다. 머리말 `parent:` 에 그 문서를 적습니다. 위계가 거꾸로 서면(L1 의 parent 가 L2) 검사기가 막습니다.
- 확정 문서(`status: confirmed`)가 초안(`draft`)을 근거로 삼으면 검사기가 알립니다. 초안은 아직 흔들리는 문서라서 근거로 삼기 이릅니다.
- 상태(status)는 손으로 바꾸지 않고 `doc_status.py` 로 올리고 내립니다. 올리기(초안 → 확정)는 위 문서 · 근거가 모두 확정이고, 빈 절이 없고, 이 문서를 적은 열린 남은 일이 없어야 됩니다. 내리기(→ 대체됨 · 폐기)는 이 문서를 위 문서 · 근거로 삼던 문서를 대신할 문서로 옮기고, 대신할 문서가 없으면 그런 문서가 남아 있는 동안 막습니다.
- 머리말 전체 = [`SCHEMA.md`](../SCHEMA.md) §6. 목차와 위계도 = [`INDEX.md`](INDEX.md)(자동 생성).

```
새 문서   python tools/new_doc.py L2 reminder "알림 사양" --parent L1_rules
검사      python tools/lint_docs.py
목차      python tools/doc_index.py
올리기    python tools/doc_status.py promote L2_reminder          (미리보기 → 괜찮으면 --apply)
내리기    python tools/doc_status.py retire L2_calendar --by L2_calendar_v2   (대신할 문서 없이 폐기 = --drop)
```
