---
name: doc_layer_rules
description: "기획 · 설계 문서는 docs/ 에 레이어(L0 ~ L3)로 쓰고 위 문서에서 내린다"
scope: 공통
metadata:
  node_type: memory
  type: feedback
  originSessionId: <세션 ID>
  modified: 2026-12-21T00:00:00.000Z
jit:
  regex: "문서|기획서|사양|설계서|레이어|docs/"
  score: 50
keywords: [문서, 기획서, 사양, 레이어]
related: [project_sample]
created: 2026-12-14
manual_weight: 0
---
# 기획 · 설계 문서는 docs/ 에 레이어(L0 ~ L3)로 쓰고 위 문서에서 내린다

새 문서는 `python tools/new_doc.py <L0|L1|L2|L3|meta> <이름> "<제목>" --parent <바로 위 문서>` 로 만들고, 첫 절 「의도」부터 채운다. 아래 레이어 문서는 바로 위 레이어 문서(parent)에서 나오며, 확정 문서는 초안을 근거로 삼지 않는다.

**Why:** 문서가 위계 없이 쌓이면 원칙(L0)과 구현 상세(L3)가 같은 높이에 놓여, 상세 문서 한 줄이 원칙을 뒤집어도 아무도 모른다. 아직 흔들리는 초안을 확정 문서의 근거로 삼으면 초안이 바뀔 때 확정 문서가 조용히 틀린다. 저자의 팀 하네스는 이 두 가지를 머리말 `layer` · `parent` 와 검사기로 막고 있다.

**How to apply:**
- 무엇을 적나: L0 = 바뀌지 않는 원칙 · 하지 않을 것, L1 = 기본 규칙 · 공식, L2 = 시스템 하나의 사양, L3 = 화면 · 기능 하나의 구현 상세. 문서 관리용은 meta.
- 문서를 만들거나 parent · refs 를 바꾸면 `python tools/lint_docs.py` → `python tools/doc_index.py` 를 돌린다. 머리말 전체 = `SCHEMA.md` §6.
- status 는 손으로 고치지 않는다. 올리기(초안 → 확정) = `python tools/doc_status.py promote <문서>`, 내리기 = `retire <문서> --by <대신할 문서>` 또는 `--drop`. 올리고 내리는 것은 사용자가 정한다 — 미리보기(관문 결과)를 보여 주고, 사용자가 정하면 `--apply` 로 쓴다.
- 아래 레이어 문서를 고치다 위 문서와 어긋나면, 아래 문서를 맞추거나 위 문서 변경을 사용자에게 먼저 묻는다. 아래 문서에서 위 원칙을 바꾸지 않는다.
