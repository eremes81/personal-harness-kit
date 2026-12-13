<div align="center">

# 🧭 개인 하네스 키트 · Personal Harness Kit

**AI 코딩 에이전트가 「내 규칙을 기억하고, 스스로 나아지는」 작업 환경**

24년 차 게임 기획자가 실제로 쓰는 하네스에서 개인정보와 회사 자료만 걷어 낸 공개판입니다.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-D97757)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-ready-412991)
![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-ready-4285F4)
![Grok Build](https://img.shields.io/badge/Grok_Build-ready-000000)

**🌐 언어:** **한국어 — 원본** · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

</div>

> [!TIP]
> 📖 **이 키트가 나온 책** — [게임 기획 실무에서 바로 쓰는 AI·클로드 코드 활용법](https://github.com/eremes81/game-design-ai-practice) (GitHub 에서 전문 무료 · 7개 언어판)
> 🧰 **처음이라면** 가장 작은 뼈대인 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) 부터 시작해도 됩니다.

**규칙을 언제 버리나?** [실제 훅으로 재현하는 사례](examples/rule-lifecycle/README.md): 데이터 검사에는 유용했던 규칙이 용어집 번역에도 끼어든 이유와, 교체 뒤 같은 두 요청에서 달라진 결과를 볼 수 있어요.

---

## ✨ 한눈에 보기

| | 기능 | 한 줄 설명 |
|:-:|---|---|
| 🧠 | **필요한 기억만 그때 넣기** | 말을 걸 때마다 대화에 맞는 규칙 · 결정 · 피드백(atom)을 찾아 AI 에게 먼저 건넵니다 |
| 🔁 | **회고가 규칙이 되는 순환** | 일간 → 주간 → 월간 회고에서 같은 발견이 3회 이상 나오면 후보로 검토하고, 실제 작업에서 유용했는지 확인한 뒤 정식 규칙으로 올립니다 |
| 📌 | **대화가 압축돼도 끊기지 않기** | 긴 대화가 압축되기 직전에 기록을 떠 두고, 압축 뒤 이어서 할 일을 다시 넣습니다 |
| 🔒 | **기억은 비공개 저장소에** | 메모리 폴더를 세션 시작 · 끝마다 비공개 git 저장소에 자동으로 올립니다 |
| 🧭 | **세션마다 역할 한 줄** | 여러 세션을 동시에 띄워도 공유 파일을 누가 쓰는지 정해 서로 덮어쓰지 않습니다 |
| 🧪 | **스스로 검사하는 키트** | 네 도구의 실제 입력 형식으로 훅을 돌려 보고, 일부러 망가뜨린 입력도 잡는지 확인합니다 |

---

## 🤔 왜 만들었나

AI 에게 규칙을 아무리 많이 적어 줘도, **읽히지 않으면 없는 규칙**입니다.

저자의 실측: 규칙 파일이 5만 자를 넘자 주입 상한(6천 자)에 잘려 **뒤쪽 89% 가 한 번도 AI 에게 전달되지 않았습니다.** 그래서 규칙을 더 쓰는 대신, 필요한 규칙만 필요한 순간에 넣는 쪽으로 바꿨습니다. 그리고 그 규칙이 어디서 왔는지, 아직 맞는지를 회고로 다시 확인합니다. 이 키트는 그 두 가지, **「제때 넣기」와 「회고로 고치기」** 를 묶은 것입니다.

---

## 🗺️ 하루가 도는 모양

```mermaid
flowchart LR
    A([🌅 세션 시작]) --> B[역할 한 줄<br/>role_line]
    A --> C[회고 밀림 알림<br/>retro_check]
    A --> D[메모리 저장소 동기화<br/>hub_git_sync]
    B & C & D --> E{{💬 말을 걸 때마다}}
    E --> F[관련 atom 주입<br/>inject_memory]
    F --> G[작업]
    G -->|대화가 길어지면| H[압축 전 기록 · 압축 뒤 인계<br/>compact_handoff]
    H --> G
    G -->|「세션 종료」| I[session-end<br/>5단계 마무리]
    I --> J[retro<br/>일간 회고 · 승격 후보]
    J --> K([🌙 세션 끝 → 저장소 push])
```

---

## 📦 구성 요소

### 🪝 훅 — 정해진 때에 자동으로 도는 장치 (`.claude/hooks/`)

| 훅 | 언제 | 하는 일 | 도구 |
|---|---|---|---|
| `inject_memory.py` | 말을 걸 때마다 | 대화에 맞는 atom 을 찾아 먼저 넣기 | 네 도구 모두 |
| `retro_check.py` | 세션 시작 | 마지막 회고가 7일 넘게 밀렸으면 알리기 | 네 도구 모두 |
| `role_line.py` | 세션 시작 | 이 세션의 역할 한 줄 | 네 도구 모두 |
| `hub_git_sync.py` | 세션 시작 · 끝 | 메모리 폴더를 비공개 저장소에 commit · push | 시작 = 네 도구 · 끝 = Claude Code |
| `compact_handoff.py` | 압축 전 · 후, 응답 · 도구 사용 뒤 | 압축에 대비한 기록 · 인계 | Claude Code |

<details>
<summary><b>🧠 inject_memory.py — 필요한 기억만 그때 넣기</b></summary>

- `memory/_jit_manifest.json` 의 atom 마다 정규식(`regex`)과 점수(`score`)가 있습니다. 프롬프트에 정규식이 맞는 atom 을 점수 순으로 **최대 3개**(`max_matches`) 골라, 본문을 **6천 자까지**(`max_atom_body`) 대화에 붙입니다.
- 역할별 점수(`scores: {orchestrator, worker}`)를 두면 `MEMORY_INJECT_ROLE` 에 따라 다르게 고릅니다. 점수가 0 이하인 역할에서는 넣지 않습니다.
- 상시 규칙은 정규식 `"."` 으로 항상 넣습니다.
- 무엇이 언제 주입됐는지는 `.claude/hooks/_injection_log.txt` 에 남습니다(공개 저장소에는 올리지 않음).
- 입력이 비었거나 깨져 있으면 아무것도 하지 않고 조용히 끝납니다. 세션을 막지 않습니다.
</details>

<details>
<summary><b>🔁 retro_check.py — 회고 밀림 알림</b></summary>

- 세션을 열 때 `memory/retro/` 의 가장 최근 회고 날짜를 봅니다.
- 7일(`STALE_DAYS`) 넘게 비었으면 「회고가 밀렸습니다」 한 줄을 컨텍스트에 넣습니다. 회고는 이 하네스가 스스로 나아지는 유일한 통로라서, 끊기면 바로 알립니다.
</details>

<details>
<summary><b>🧭 role_line.py — 세션 역할</b></summary>

- 실행 스크립트에서 `CLAUDE_ROLE`(예: `집허브` · `집필`)을 넣어 세션을 열면, 첫 줄에 그 세션이 무엇을 써도 되는지 한 줄로 알려 줍니다.
- 역할표는 `memory/rnr.md`(예시)에 있습니다. 공유 색인(MEMORY.md · 주입 목록 · 회고 색인 · 전역 스킬)은 허브 세션만 쓰는 식으로, 동시에 띄운 세션끼리 덮어쓰지 않게 합니다.
</details>

<details>
<summary><b>🔒 hub_git_sync.py — 비공개 메모리 저장소</b></summary>

- 메모리 폴더가 git 저장소이면 세션 시작 · 끝마다 commit → fetch → push 합니다.
- **pull · rebase 를 하지 않습니다.** 쓰는 곳이 하나라는 전제라, 원격에 모르는 커밋이 있으면 push 하지 않고 경보만 냅니다.
- 동시 세션 잠금(10분), 5분 넘은 `index.lock` 자가 정리, git 1회 20초 제한, 인증 창 차단이 들어 있습니다.
- 결과는 세션 첫 줄 `[허브 …] 이번 시작: push 성공 · 미전송 0` 으로 보입니다. 실패해도 세션은 막지 않습니다.
</details>

<details>
<summary><b>📌 compact_handoff.py — 압축돼도 끊기지 않기 (Claude Code)</b></summary>

- `gate`(응답 · 도구 사용 뒤): 컨텍스트가 자동 압축 직전까지 차면 AI 에게 「인계를 먼저 쓰라」고 요청합니다.
- `snapshot`(압축 직전): 사용자 지시 원문 · 고친 파일 · 커밋을 뽑은 요약과 대화 기록 사본을 남깁니다. 압축은 막지 않습니다.
- `resume`(압축 뒤): 써 둔 인계를 가리키거나, 없으면 요약으로 인계를 쓰게 합니다.
- 자리를 비운 사이 일어나는 압축도 `snapshot` + `resume` 으로 메웁니다. 자체 시험 = `.claude/hooks/test_compact_handoff_after_compact.py`.
</details>

### 🧰 스킬 — 상황에 맞춰 AI 가 따르는 절차 (`.claude/skills/`)

| 스킬 | 이럴 때 | 하는 일 |
|---|---|---|
| `session-end` | 「세션 종료」 「마무리」 「회고」 | 5단계 마무리 — 일간 회고 → atom 점검 → 스킬 자동 개선 → 검증 → 인계 · 색인 정리 |
| `retro` | 「주간 회고」 「atom 승격」 | 일간 · 주간 · 월간 회고와 승격 게이트(아래 🔁 절) |
| `session-recovery` | 「세션 끊겼어」 | 끊긴 세션의 사용자 발화 · 압축 요약 · 마지막 보고를 뽑아 새 세션이 이어받기 |
| `verify-gate` | AI 결과를 보고서에 넣기 전 | 자기 검증 → 결정론 grep → 사람, 3중 검증 |
| `honest-prompt` | 작업 지시를 쓸 때 | 맥락 · 출력 형식 · 지어내기 차단 · 검증 요청 4칸으로 프롬프트 조립 · 점검 |
| `decision-track` | 「전에 이거 정했었나?」 | 결정을 카드(id · 책임자 · 근거)로 남기고 영향받는 곳을 역추적 |
| `meeting-to-decisions` | 회의록 정리 | 결정 · 책임자 · 근거 · 후속 네 칸 추출, 책임자가 비면 반려 |
| `tool-curate` | 도구가 너무 많아졌을 때 | 버전 관리 기록으로 사용도를 점수화해 정리 후보 고르기 |
| `verified-handoff-backup` | 외부로 백업 · 인계할 때 | SHA256 으로 원본 ↔ 백업을 대조해 낡은 백업 적발 |

### 🛠️ 도구 (`tools/`) · 명령 (`.claude/commands/`) · 상태 표시줄

| 도구 | 하는 일 |
|---|---|
| `new_atom.py` | 새 atom 을 머리말 틀에 맞춰 만들고 `MEMORY.md` 색인에 한 줄 추가 |
| `build_manifest.py` | atom 머리말의 `jit:` 블록으로 주입 목록(`_jit_manifest.json`)을 다시 만들기 · `--check` 로 어긋남 확인 |
| `lint_frontmatter.py` | 머리말 검사 — 필수 필드 · 허용 값 · 이름 = 파일명 · 정규식 · `related` 링크 · 회고 파일 이름 |
| `jit_check.py` | 주입 목록 점검 — 깨진 경로 · 미등록 atom · 정규식 · 색인 누락 · 본문 길이 · 상시 규칙 자리 |
| `atom_autoscore.py` | 회고에 다시 나온 횟수 · 최근성 · 수동 가중치 · 신규 보호 · 노후 감쇠로 atom 점수 다시 매기기 |
| `extract_session_digest.py` | 그날 대화 기록과 회고 수신함을 한 장으로 요약(일간 회고 재료) |
| `retro_inbox.py` | 대화 밖에서 한 일 · 결정을 회고 수신함에 한 줄 넣기 |
| `sync_agent_docs.py` | `CLAUDE.md` → `AGENTS.md` · `GEMINI.md` 사본 동기화(+ 스킬 목록) |
| `kit_selfcheck.py` | 키트 전체 자체검사 |

- **명령 6개**: `memory`(메모리 보기 · 검색 · 추가) · `memory-optimize`(깨진 링크 · 중복 · 고아 파일 진단) · `scan-pii`(개인정보 스캔) · `clean-repo` · `explain` · `sync`(비공개 메모리 저장소 점검)
- **상태 표시줄** `.claude/statusline.py`: 오른쪽 끝에 컨텍스트 사용량 막대(🟩 50% 미만 · 🟨 80% 미만 · 🟥 그 이상)와 토큰 수를 그립니다(Claude Code).

### 🧠 메모리 — atom 과 회고 (`memory/`)

```
memory/
├── MEMORY.md               # 색인 — 세션마다 읽힌다. 한 줄 포인터만
├── collab_rules.md         # atom: 상시 작업 규칙(항상 주입)
├── user_preferences.md     # atom: 사용자 정보 · 선호
├── project_sample.md       # atom: 진행 중인 일
├── rnr.md                  # atom: 세션 역할표
├── pending-…md             # 승격 대기 atom(주입 안 함)
├── _jit_manifest.json      # 주입 목록 — build_manifest.py 가 만든다
└── retro/
    ├── daily/YYYY-MM-DD.md # 일간 회고 (+ inbox/ 수신함)
    ├── weekly/YYYY-Www.md  # 주간 회고
    └── YYYY-MM.md          # 월간 회고
```

atom 하나에는 규칙 하나만 둡니다. 머리말 꼴은 이렇습니다(전체 = [`SCHEMA.md`](SCHEMA.md)).

```yaml
---
name: project_sample                 # 파일 이름과 같다
description: "가상 프로젝트 — 목표 · 결정 · 진입 파일"
metadata: {node_type: memory, type: project}   # user | feedback | project | reference
status: pending                      # (선택) 승격 대기면 주입 안 함
jit:                                 # (선택) 있으면 주입 목록에 오른다
  regex: "사이드 프로젝트|일정 공유"
  score: 70
created: 2026-01-05                  # (선택) 점수 계산에 쓴다
---
```

> 예시 atom · 회고는 **전부 가상**이고 한국어로 쓰여 있습니다. 지우고 자기 것으로 채우면 됩니다.

---

## 🔁 회고가 규칙이 되는 순환

```mermaid
flowchart LR
    A[📝 일간 회고<br/>「반복 발견」 한 줄] --> B{주간: 같은 발견이<br/>3회 이상 나왔나?}
    B -- 아니오 --> A
    B -- 예 --> C[⏳ pending atom<br/>new_atom --pending]
    C --> D[🧪 1~4주 운영<br/>쓸모 있었나 회고에 기록]
    D --> E{retro promote}
    E -- 승격 --> F[✅ 정식 atom<br/>jit 블록 · build_manifest]
    E -- 폐기 --> G[🗑️ 지우고 사유 한 줄]
    E -- 보류 --> D
    F --> H[🧠 다음 세션부터 자동 주입]
    H --> A
```

- **한 번은 우연, 두 번은 우연일 수도, 세 번이면 패턴**입니다. 직감을 곧바로 규칙으로 만들면 검증 안 된 규칙이 쌓여 아무도 규칙을 믿지 않게 됩니다.
- 점수는 `atom_autoscore.py` 가 회고를 읽어 매깁니다. 자주, 최근에 다시 나오는 atom 이 위로 올라오고, 오래 안 쓰인 atom 은 내려갑니다.
- 자세한 절차는 [`retro` 스킬](.claude/skills/retro/SKILL.md) 4절에 있습니다.

---

## 🚀 시작하기

### 1) 폴더째 열기 — 네 도구 공통

```bash
git clone https://github.com/eremes81/personal-harness-kit
cd personal-harness-kit
python tools/kit_selfcheck.py      # 모든 항목이 ✅ 면 준비 끝
```

| 도구 | 읽는 지침 | 훅 설정 | 처음 한 번 |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | 폴더 열기 |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | 폴더에서 `codex` → 프로젝트 훅 신뢰 승인 |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json` (프롬프트 훅 이름만 `BeforeAgent`) | 폴더에서 `gemini` |
| **Grok Build** | `AGENTS.md` | `.claude/settings.json` 을 그대로 읽음 | `grok` → `/hooks-trust` |

에이전트에게 「사이드 프로젝트 일정 공유 도구 어디까지 했지?」라고 물어보세요. 훅 출력에 예시 atom(`project_sample`)이 포함되면 성공입니다. 다른 atom이 먼저 나와도 괜찮습니다.

> [!NOTE]
> 네 도구 모두 「stdin 으로 JSON 을 받고, stdout JSON 의 `hookSpecificOutput.additionalContext` 를 컨텍스트에 붙인다」는 같은 규약을 씁니다. 그래서 훅 파일은 한 벌이고, 도구마다 설정 파일과 지침 파일 이름만 다릅니다. Claude Code 는 스킬을 스스로 찾고, 다른 도구는 `AGENTS.md` · `GEMINI.md` 끝의 스킬 목록을 보고 `SKILL.md` 를 읽어 따릅니다.

### 2) 내 것으로 만들기

```bash
# ① 새 atom 만들기 → ② 주입 목록 갱신 → ③ 검사
python tools/new_atom.py feedback report_table_first "보고는 변경 요약 표로 끝낸다" --regex "보고|요약 표"
python tools/build_manifest.py
python tools/lint_frontmatter.py && python tools/jit_check.py

# 규칙(CLAUDE.md)을 고쳤으면 사본 갱신
python tools/sync_agent_docs.py

# 대화 밖에서 한 일을 회고 수신함에
python tools/retro_inbox.py "회의에서 출시일을 3월로 확정"
```

**메모리를 비공개로 보관하려면** `memory/` 안에서 `git init` 하고 **비공개** 원격을 붙이세요. `hub_git_sync.py` 가 세션 시작 · 끝마다 올립니다.

> [!WARNING]
> 개인 메모리를 이 공개 키트의 fork 에 커밋하지 마세요. `memory/` 는 별도의 비공개 저장소로 두는 것을 전제로 합니다(회고 수신함 `memory/retro/daily/inbox/` 는 `.gitignore` 에 들어 있습니다).

### 3) 전역 설치 — 모든 폴더에서 쓰기

1. `.claude/hooks/` · `.claude/statusline.py` 를 `~/.claude/` 로, 스킬 · 명령을 `~/.claude/skills/` · `~/.claude/commands/` 로 복사합니다.
2. `global-settings.example.json` 을 `~/.claude/settings.json` 에 합칩니다.
3. 메모리는 `~/.claude/projects/<프로젝트 키>/memory/` 에 두고 `CLAUDE_MEMORY_PROJECT_KEY` 를 넣습니다. 프로젝트 키는 Claude Code 를 연 폴더 경로에서 영숫자 · `-` 밖의 글자를 `-` 로 바꾼 이름입니다(예: `D:\work\my-kit` → `D--work-my-kit`).

### ⚙️ 환경변수

| 이름 | 뜻 | 기본 |
|---|---|---|
| `HARNESS_MEMORY_DIR` | 메모리 폴더를 직접 지정 | — |
| `CLAUDE_MEMORY_PROJECT_KEY` | 전역 설치 때 메모리 폴더 이름 | — |
| `CLAUDE_ROLE` | 세션 역할(`memory/rnr.md`) | 단발 |
| `MEMORY_INJECT_ROLE` | 주입 역할(`worker` · `orchestrator`) | `worker` |
| `HUB_REPO` · `HUB_LABEL` | 메모리 저장소 경로 · 첫 줄 표시명 | 메모리 폴더 |
| `CLAUDE_TRANSCRIPT_DIR` | 세션 요약이 읽을 대화 기록 폴더 | 자동 탐색 |
| `COMPACT_HANDOFF_TEAM_REPO` 외 | 팀 저장소 인계 규약을 쓸 때만 | — |

메모리 폴더를 찾는 순서: `HARNESS_MEMORY_DIR` → 키트 안 `memory/` → 열린 폴더의 `memory/` → `~/.claude/projects/<키>/memory/`

---

## 🧪 자체검사

`python tools/kit_selfcheck.py` 한 번으로 아래를 모두 봅니다. 훅은 임시 홈 폴더에서 돌려 이 PC 의 `~/.claude` 를 건드리지 않습니다.

- **문법 · 설정** — 모든 `.py` 문법, 도구별 설정 4종의 JSON · 훅 파일 경로
- **네 도구 실동작** — Claude Code · Codex · Gemini CLI · Grok Build 의 입력 형식으로 주입 훅 실행(Gemini 는 이벤트 이름 `BeforeAgent` 를 그대로 돌려받는지까지), 빈 입력 · 깨진 JSON 은 조용히 끝나는지
- **세션 시작 훅 · 압축 인계** — 역할 · 회고 알림 · 저장소 동기화 출력, 압축 인계 자체 시험
- **메모리 시스템** — 머리말 검사(일부러 망가뜨린 atom 을 잡는지까지), 주입 목록 = atom 머리말, 주입 점검, 점수 리포트, 회고 스킬 연결, 수신함 → 세션 요약
- **공개 게이트** — 이메일 · 전화번호 · 개인 홈 경로 · 토큰(검사기가 실제로 잡는지 자기 시험 포함)

---

## 📁 폴더 구조

```
personal-harness-kit/
├── CLAUDE.md · AGENTS.md · GEMINI.md   # 상시 규칙(원본 + 자동 사본)
├── SCHEMA.md                           # 머리말(YAML frontmatter) 구조
├── .claude/
│   ├── settings.json                   # Claude Code · Grok Build 훅 · 상태 표시줄
│   ├── hooks/                          # 훅 5개 + 압축 인계 자체 시험
│   ├── skills/                         # 스킬 9개
│   ├── commands/                       # 명령 6개
│   └── statusline.py
├── .codex/hooks.json                   # OpenAI Codex
├── .gemini/settings.json               # Gemini CLI
├── global-settings.example.json        # 전역 설치용 예시
├── memory/                             # atom · 회고 예시(가상)
└── tools/                              # 메모리 · 회고 도구와 자체검사
```

---

## 🆚 harness-starter-kit 과 무엇이 다른가

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) | **personal-harness-kit** |
|---|---|---|
| 성격 | 책 부록으로 만든 가장 작은 뼈대 | 저자가 실제로 쓰는 하네스의 공개판 |
| 훅 | 2개 (메모리 주입 · 회고 알림) | 5개 (+ 세션 역할 · 메모리 저장소 동기화 · 압축 인계) |
| 스킬 · 명령 | 없음 | 스킬 9개 · 명령 6개 |
| 메모리 도구 | 새 메모리 · 매니페스트 생성 | atom 만들기 · 머리말 검사 · 점수 · 승격 게이트 · 세션 요약 |
| 처음이라면 | 여기서 시작 | 뼈대가 돈 뒤 필요한 것만 가져오기 |

---

## 📚 책

| | |
|---|---|
| 📖 **[게임 기획 실무에서 바로 쓰는 AI·클로드 코드 활용법](https://github.com/eremes81/game-design-ai-practice)** | 이 하네스를 처음부터 만들어 가는 기록입니다. 1.3(메모리 · 권한 · 세팅) · 21부(자가 개선) · 24부(운영). GitHub 전문 무료 · 7개 언어판 |
| 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)** (한빛미디어, 2026) | 비개발 직장인을 위한 책입니다. 부록이 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) |

## 📜 라이선스

MIT — [`LICENSE`](LICENSE). 자유롭게 쓰고, 고치고, 나눠 쓰세요.
