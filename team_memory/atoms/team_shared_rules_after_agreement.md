---
name: team_shared_rules_after_agreement
description: "team_memory/shared/ 의 공통 규칙과 팀 atom 은 회고에서 합의한 뒤에만 바꾼다"
scope: 팀
metadata:
  node_type: memory
  type: feedback
  originSessionId: <세션 ID>
  modified: 2026-12-14T00:00:00.000Z
jit:
  regex: "shared/|공통 규칙|팀 규칙|팀 atom|team_memory|컨벤션"
  score: 60
keywords: [공통 규칙, 팀 규칙, 컨벤션]
related: [team_commit_name_tag]
created: 2026-12-14
manual_weight: 0
---
# team_memory/shared/ 의 공통 규칙과 팀 atom 은 회고에서 합의한 뒤에만 바꾼다

팀 전원에게 적용되는 것(`team_memory/shared/` · `team_memory/atoms/`)은 한 사람이 조용히 고치지 않는다. 회고에서 팀이 합의한 뒤에만 바꾼다. 다른 팀원의 폴더(`team_memory/<이름>/`)는 읽기만 한다.

**Why:** 공통 규칙을 한 사람이 바꾸면 나머지 팀원은 옛 규칙으로 계속 일한다. 모두에게 적용되는 것일수록 바꾸는 문턱을 높인다.

**How to apply:**
- `shared/` · 팀 atom 을 고치라는 요청이 오면 「회고에서 합의한 내용인가」를 먼저 확인한다. 아니면 고칠 안을 보이고 회고 안건으로 남긴다.
- 나 혼자의 예외는 내 `memory/` 나 `team_memory/<내 이름>/notes.md` 에 둔다.
- 개인 규칙을 팀으로 올리는 길은 회고 스킬의 승격 게이트를 따른다(여러 사람에게 쓸모가 확인된 뒤 `python tools/new_atom.py ... --team`).
