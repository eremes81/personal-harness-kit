# User Profile - 사용자 (색인 틀)

> 이 파일은 세션마다 자동으로 읽히는 **색인**이다. 내용은 각 atom 에 두고, 여기엔 한 줄 포인터만 둔다.
> 아래 항목은 전부 가상 예시다. 자기 내용으로 바꿔 쓴다.

## 필수 지침 (MUST FOLLOW)

- **기본 언어: 한국어** — 대화 · 진행 표시 · 코멘트 모두 한국어.
- **서브 언어: 영어** — 한국어 외 언어가 필요하면 영어만.
- **말투: 존대말** — 혼용 금지.

## 참조 파일

- 상시 작업 규칙: [collab_rules.md](collab_rules.md) — 결과 보고 형식 · 근거 없는 숫자 금지 · 범위 지키기
- 사용자 정보 · 협업 선호: [user_preferences.md](user_preferences.md)
- **사이드 프로젝트 A**(가상): [project_sample.md](project_sample.md) — 일정 공유 웹 도구 · 진입 = `<작업 폴더>/side-project-a/NEXT_SESSION.md`
- 세션 역할표: [rnr.md](rnr.md) — 허브 · 집필 · 단발 세션이 각각 무엇을 쓰나
- [「없다」고 말하기 전에 검색 범위부터](pending-check_before_claim.md) — (승격 대기) retro 4절 예시
- [기획 · 설계 문서는 docs/ 에 레이어(L0 ~ L3)로 쓰고 위 문서에서 내린다](doc_layer_rules.md)
- [해결 못 한 남은 일은 인계 · 회고 끝이 아니라 남은 일 대장에 넣는다](open_items_not_doc_tail.md)

### 회고 (retro/)

- 구조/규칙: [retro/README.md](retro/README.md) · 흐름: **일간** (`retro/daily/YYYY-MM-DD.md`) → **주간** (`retro/weekly/YYYY-Www.md`) → **월간** (`retro/YYYY-MM.md`)
- 최근 일간: [2026-01-05](retro/daily/2026-01-05.md) — (가상) manifest 정규식 보강 · 사이드 프로젝트 A 저장소 결정
- 최근 주간: [W02](retro/weekly/2026-W02.md) (01/05~01/11)

## 다음 세션 우선 확인

- **사이드 프로젝트 A** — 달력 주간 보기 착수 전 D2(SQLite) 유지 여부 확인. 상세 = [[project_sample]]
- **JIT 점검** — 새 atom 을 만들면 `python ~/.claude/tools/jit_check.py` 로 미등록 · 깨진 경로부터 본다.

# Memory Scope

## 이 PC = 개인 PC

- 개인 작업 · 사이드 프로젝트 · 회고. 업무 PC 경로는 참조하지 않는다.

## 업무 PC

- 회사 프로젝트 실무. 이 메모리에는 업무 내용을 적지 않는다.

# 인프라

## JIT atom 주입 시스템

- 훅: `inject_memory.py`(UserPromptSubmit) + `retro_check.py`(SessionStart) · 검사 = `~/.claude/tools/jit_check.py`
- manifest = `memory/_jit_manifest.json` · 로그 = `~/.claude/hooks/_injection_log.txt`
- 훅은 등록이 아니라 **새 세션 시작**에서 실행된다 — 등록 뒤 실제 발화로 확인한다.

## 스킬 · 명령

- 「세션 종료」/「마무리」 → `session-end` · 끊긴 세션 이어받기 → `session-recovery` · AI 출력 검증 → `verify-gate`
