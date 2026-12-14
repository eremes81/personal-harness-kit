---
name: team_commit_name_tag
description: "팀 저장소 커밋 메시지는 [이름] 으로 시작하고, 무엇보다 왜를 쓴다"
scope: 팀
metadata:
  node_type: memory
  type: feedback
  originSessionId: <세션 ID>
  modified: 2026-12-14T00:00:00.000Z
jit:
  regex: "커밋|commit|푸시|push"
  score: 60
keywords: [커밋, commit, 푸시]
related: [team_shared_rules_after_agreement]
created: 2026-12-14
manual_weight: 0
---
# 팀 저장소 커밋 메시지는 [이름] 으로 시작하고, 무엇보다 왜를 쓴다

팀 저장소에 커밋할 때 메시지는 `[이름] 무엇을 왜 바꿨는지 한 줄` 꼴로 쓴다. 정본은 `team_memory/shared/commit_rules.md` 다.

**Why:** 여러 사람이 같은 저장소를 쓰면 누가 한 작업인지가 로그에서 바로 보여야 한다. 바꾼 파일 목록은 diff 가 이미 보여 주므로, 메시지에는 diff 에 없는 이유를 쓴다.

**How to apply:**
- 커밋을 도울 때 `[이름]` 을 먼저 확인한다. 세션 시작 줄(`team_line`)이 사람을 특정하지 못했으면 추측하지 말고 묻는다.
- 팀 규칙이라 개인 취향보다 먼저 따른다. 바꾸려면 회고에서 합의한 뒤 `shared/commit_rules.md` 를 고친다([[team_shared_rules_after_agreement]]).
