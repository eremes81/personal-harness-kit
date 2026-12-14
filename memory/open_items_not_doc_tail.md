---
name: open_items_not_doc_tail
description: "해결 못 한 남은 일은 인계 · 회고 끝이 아니라 남은 일 대장에 넣는다"
scope: 공통
metadata:
  node_type: memory
  type: feedback
  originSessionId: <세션 ID>
  modified: 2026-12-14T00:00:00.000Z
jit:
  regex: "남은 일|인계|핸드오프|다음 세션|미뤄|보류"
  score: 50
keywords: [남은 일, 인계, 다음 세션, 보류]
related: [collab_rules]
created: 2026-12-14
manual_weight: 0
---
# 해결 못 한 남은 일은 인계 · 회고 끝이 아니라 남은 일 대장에 넣는다

세션 안에 끝내지 못한 일은 `python tools/open_items.py add <이름> "<한 줄>" --owner me|ai|check|other:<누구>` 로 대장(`memory/open_items/`)에 넣는다. 인계 · 회고에는 `open_items/<이름>` 으로만 가리킨다. 닫을 때는 근거를 붙인다: `close <이름> --by "<커밋 · 문서 · 확인 결과>"`.

**Why:** 인계 · 회고 끝의 「남은 일」 목록은 다음 세션이 그 문서를 열어야만 보인다. 문서가 쌓이면 남은 일이 흩어져 묵고, 다른 문서에 옮겨 적은 것이 해결한 것처럼 읽힌다. 저자의 팀 하네스는 그래서 남은 일을 항목 하나에 파일 하나로 두고, 세션을 열 때마다 사람별 수와 오래된 항목을 한 줄로 보인다.

**How to apply:**
- 해결할 사람을 고른다: me = 사용자 판단, ai = AI 가 할 일, check = 사람이 눈 · 귀로 확인할 일, other:<누구> = 다른 사람.
- 기다리는 일은 `wait <이름> --until "<풀리는 조건>"` 으로 조건을 적는다. 조건 없는 보류는 방치와 구분되지 않는다.
- 인계 문서를 닫을 때는 `python tools/handoff_close.py <인계> --apply`. 남은 일을 대장에 넣었으면 머리말에 `status: registered` · `registered_in: "open_items/<이름>"` 을 적는다.
- 대장에 넣은 것은 저장이지 해결이 아니다. 「대장에 넣었습니다」로 일을 끝냈다고 보고하지 않는다.
