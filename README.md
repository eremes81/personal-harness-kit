# 개인 하네스 키트 (Personal Harness Kit)

**🌐 언어:** **한국어 — 원본** · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

📖 이 키트가 나온 책 → **[게임 기획 실무에서 바로 쓰는 AI·클로드 코드 활용법](https://github.com/eremes81/game-design-ai-practice)** (GitHub 에서 전문 무료)

> 24년 차 게임 기획자가 실제로 쓰는 AI 코딩 에이전트 개인 하네스에서 개인정보와 회사 자료를 걷어 낸 판입니다.
> 말을 걸 때마다 관련 규칙을 찾아 먼저 넣고, 회고가 밀리면 알리고, 대화가 압축될 때 인계를 남기고, 메모리를 비공개 저장소에 자동으로 올립니다.
> **Claude Code · OpenAI Codex · Gemini CLI · Grok Build** 에서 같은 폴더가 그대로 돕니다.

---

## 0. 어떤 키트인가

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) | **personal-harness-kit** (이 저장소) |
|---|---|---|
| 성격 | 책 부록으로 만든 가장 작은 뼈대 | 저자가 실제로 쓰는 하네스의 공개판 |
| 훅 | 2개 (메모리 주입 · 회고 알림) | 5개 (+ 세션 역할 · 메모리 저장소 동기화 · 압축 인계) |
| 스킬 | 없음 | 9개 (회고 · atom 승격 포함) |
| 처음이라면 | 여기서 시작 | 뼈대가 돈 뒤 필요한 것만 가져오기 |

## 1. 들어 있는 것

**훅** (`.claude/hooks/`)

| 파일 | 언제 | 하는 일 |
|---|---|---|
| `inject_memory.py` | 말을 걸 때마다 | `memory/_jit_manifest.json` 의 정규식으로 지금 대화에 맞는 메모리(atom)를 찾아 먼저 넣는다 |
| `retro_check.py` | 세션 시작 | 마지막 회고가 밀렸으면 알린다 |
| `role_line.py` | 세션 시작 | 이 세션의 역할(허브 · 집필 · 단발) 한 줄을 넣는다 → `memory/rnr.md` |
| `hub_git_sync.py` | 세션 시작 · 끝 | 메모리 폴더를 **비공개** git 저장소에 commit · push. 원격이 앞서 있으면 push 하지 않고 경보 |
| `compact_handoff.py` | 압축 전 · 후, 도구 사용 뒤 | 압축 전에 기록을 떠 두고, 압축 뒤 이어받을 내용을 다시 넣는다 (Claude Code 전용) |

**스킬** (`.claude/skills/`)

| 스킬 | 하는 일 |
|---|---|
| `session-end` | 세션 마무리 5단계 — 회고 · 메모리 점검 · 스킬 개선 · 검증 · 인계 |
| `retro` | 일간 · 주간 · 월간 회고, 반복 발견 → 승격 대기 atom → 측정 → 정식 atom |
| `session-recovery` | 끊긴 세션을 새 세션이 이어받기 |
| `verify-gate` | AI 출력을 결정 · 데이터 · 보고서에 넣기 전 3중 검증 |
| `honest-prompt` | 작업 지시 프롬프트 점검 |
| `decision-track` | 결정을 카드(id · 책임자 · 근거)로 남기기 |
| `meeting-to-decisions` | 회의록에서 결정 뽑기 |
| `tool-curate` | 안 쓰는 도구 · 스크립트 감사 |
| `verified-handoff-backup` | 검증된 백업 · 인계 |

**규칙 · 메모리 틀 · 도구**

- `CLAUDE.md` — 상시 작업 규칙. 저자가 실제로 쓰는 규칙에서 사건 묘사만 뺐다. `AGENTS.md` · `GEMINI.md` 는 자동 사본.
- `memory/` — 색인(`MEMORY.md`), 예시 atom 3개, 승격 대기 예시 1개, 세션 역할표(`rnr.md`), 주입 목록(`_jit_manifest.json`), 회고 틀. **전부 가상 예시**.
- `tools/kit_selfcheck.py` — 네 도구 규약으로 훅을 실제로 돌려 보는 자체검사.
- `tools/jit_check.py` — 주입 목록 점검.
- `tools/sync_agent_docs.py` — 지침 사본 동기화.
- `SCHEMA.md` — atom · 회고 · 주입 목록의 머리말(YAML frontmatter) 구조와 허용 값.
- `tools/new_atom.py` — 새 atom 만들기(머리말 · 색인 한 줄까지).
- `tools/build_manifest.py` — atom 머리말의 `jit:` 블록으로 주입 목록을 다시 만든다.
- `tools/lint_frontmatter.py` — 머리말 검사(필수 필드 · 허용 값 · 이름 · 정규식 · 링크 · 회고 파일 이름).
- `tools/atom_autoscore.py` — 회고에 다시 나온 횟수 · 최근성으로 atom 점수를 다시 매긴다.
- `tools/extract_session_digest.py` · `tools/retro_inbox.py` — 그날 대화 기록과 회고 수신함을 한 장으로 뽑기 · 수신함에 한 줄 넣기(회고 재료).
- `.claude/commands/` — 명령 6개: `memory` · `memory-optimize` · `scan-pii` · `clean-repo` · `explain` · `sync`(비공개 메모리 저장소 점검).
- `.claude/statusline.py` — 상태 표시줄(컨텍스트 사용량 막대, Claude Code).

## 2. 쓰는 법 (폴더째 열기)

1. Python 3.8 이상, git.
2. 이 저장소를 받아서, 그 폴더에서 에이전트를 실행합니다.

| 도구 | 읽는 지침 | 훅 설정 | 처음 한 번 |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | 폴더 열기 |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | 폴더에서 `codex` → 프로젝트 훅 신뢰 승인 |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json` (프롬프트 훅 이름만 `BeforeAgent`) | 폴더에서 `gemini` |
| **Grok Build** | `AGENTS.md` | `.claude/settings.json` 을 그대로 읽음 | `grok` → `/hooks-trust` |

3. 확인:
   - `python tools/kit_selfcheck.py` 를 실행해 모든 항목이 ✅ 인지 봅니다.
   - 에이전트에게 「사이드 프로젝트 일정 공유 도구 어디까지 했지?」라고 물어봅니다. 예시 메모리가 먼저 떠오르면 성공입니다.

- 훅은 네 도구 모두 「stdin 으로 JSON 을 받아, stdout JSON 의 `hookSpecificOutput.additionalContext` 를 컨텍스트로 붙인다」는 같은 규약을 씁니다. 그래서 훅 파일은 한 벌이고, 도구별로 설정 파일과 지침 파일 이름만 다릅니다.
- 스킬은 Claude Code 가 스스로 찾습니다. 다른 도구는 `AGENTS.md` · `GEMINI.md` 끝의 스킬 목록을 보고 `SKILL.md` 를 읽어 따릅니다.
- `compact_handoff.py` 는 Claude Code 의 압축 이벤트와 대화 기록 형식을 쓰므로 Claude Code 에서만 등록했습니다. 다른 도구에서는 조용히 끝납니다.

## 3. 내 것으로 만들기

1. `memory/` 의 예시를 지우고 자기 규칙 · 결정 · 피드백을 atom 하나에 하나씩 씁니다. 새 atom 은 `python tools/new_atom.py <type> <name> "<한 줄>" --regex "<조건>"` 으로 만들고, `python tools/build_manifest.py` → `python tools/lint_frontmatter.py` → `python tools/jit_check.py` 순서로 목록을 갱신 · 검사합니다. 머리말 구조는 `SCHEMA.md`, 회고와 승격 절차는 `retro` 스킬에 있습니다.
2. `CLAUDE.md` 를 자기 규칙으로 고친 뒤 `python tools/sync_agent_docs.py` 를 실행합니다.
3. 메모리를 비공개로 보관하려면 `memory/` 안에서 `git init` 하고 **비공개** 원격을 붙입니다. 그러면 `hub_git_sync.py` 가 세션 시작 · 끝마다 올립니다. ⚠ 개인 메모리를 이 공개 키트의 fork 에 커밋하지 마세요.
4. 세션 역할을 쓰려면 실행 스크립트에서 `CLAUDE_ROLE` 을 넣습니다(예: `집허브`). 역할표는 `memory/rnr.md`.

**전역 설치**(모든 폴더에서 쓰기)

- 훅을 `~/.claude/hooks/` 에 복사하고, `global-settings.example.json` 을 `~/.claude/settings.json` 에 합칩니다.
- 메모리는 `~/.claude/projects/<프로젝트 키>/memory/` 에 두고, `CLAUDE_MEMORY_PROJECT_KEY` 에 그 폴더 이름을 넣습니다. 다른 위치라면 `HARNESS_MEMORY_DIR` 을 씁니다.
- 훅이 메모리 폴더를 찾는 순서: `HARNESS_MEMORY_DIR` → 키트 안 `memory/` → 열린 폴더의 `memory/` → `~/.claude/projects/<키>/memory/`

## 4. 책

- 📖 **[게임 기획 실무에서 바로 쓰는 AI·클로드 코드 활용법](https://github.com/eremes81/game-design-ai-practice)** — 이 하네스를 처음부터 만들어 가는 기록(1.3 메모리 · 권한 · 세팅, 21부 자가 개선, 24부 운영). GitHub 전문 무료 · 7개 언어판.
- 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)** (한빛미디어, 2026) — 비개발 직장인을 위한 책. 부록이 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit).

## 5. 라이선스

MIT — `LICENSE` 참조. 자유롭게 쓰고 고치고 나눠 쓰세요.
