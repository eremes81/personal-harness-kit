<div align="center">

# 🧭 개인 하네스 키트 · Personal Harness Kit

**AI 코딩 에이전트에 필요한 규칙만, 필요한 순간에 불러오는 하네스**

24년 차 게임 기획자가 실제로 쓰는 하네스에서 개인정보와 회사 자료만 걷어 낸 공개판입니다.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-D97757)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-ready-412991)
![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-ready-4285F4)
![Grok Build](https://img.shields.io/badge/Grok_Build-ready-000000)

**🌐 언어:** **한국어 — 원본** · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [Tiếng Việt](README.vi.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

</div>

> [!TIP]
> 💛 **도움이 되었다면 책으로 응원해 주세요** — [『게임 기획 실무에서 바로 쓰는 AI·클로드 코드 활용법』](https://www.yes24.com/product/goods/192113087)(YES24 전자책) · [『직장인을 위한 AI 업무 설계의 기술』](https://www.yes24.com/product/goods/196815993)(한빛미디어, YES24)
>
> 📖 **이 키트가 나온 책** — [게임 기획 실무에서 바로 쓰는 AI·클로드 코드 활용법](https://github.com/eremes81/game-design-ai-practice) (GitHub 에서 전문 무료 · 7개 언어판)
> 🧰 **처음이라면** 가장 작은 뼈대인 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) 부터 시작해도 됩니다.
>
> 🥚 **저자의 유튜브 채널** — [AI-K-Eggman](https://www.youtube.com/@AI-K-Eggman) (코믹하게 접근하기 위한 방법)

**규칙을 언제 버리나?** [실제 훅으로 재현하는 사례](examples/rule-lifecycle/README.md): 데이터 검사에는 유용했던 규칙이 용어집 번역에도 끼어든 이유와, 교체 뒤 같은 두 요청에서 달라진 결과를 볼 수 있어요.

**필요한 규칙을 얼마나 잘 골라내나?** [고정 문항 100개로 실제 훅 비교](benchmarks/rule_retrieval_v1/README.md): 미주입·전체 주입·선택 주입의 정밀도와 재현율, 틀린 사례를 확인하세요.

[구간별 검색 개선 비교: 100 + 72 고정 문항](benchmarks/rule_retrieval_v2/README.md) (선택 기능, 합성 데이터 평가, 독립 블라인드 아님).

[새 분야 72문항의 별도 작성 검증: 일반화 실패 결과](benchmarks/rule_retrieval_v3/README.md). 높은 기존 점수가 새로운 분야에 그대로 이어지지 않았습니다.

[규칙 차림표: 모델이 설명을 보고 고르게 한 비교](benchmarks/rule_menu_v1/README.md). 새 분야 60문항에서 재현율이 39%에서 100%로 올랐습니다(선택 기능, Claude Code · AI 합성 문항 · 규칙 8개). 작은 모델은 필요 없는 규칙도 읽었습니다. 켜려면 `memory/_jit_manifest.json` 의 `config` 에 `"rule_menu_chars": 2000` 을 넣으세요.

---

## 🚀 5분 시작: 폴더에서 첫 규칙 확인

아래는 Claude Code가 이미 설치된 경우예요. 첫 시험은 전역 설치나 개인 메모리 없이 새 복제본에서 진행하세요.

```bash
git clone https://github.com/eremes81/personal-harness-kit.git
cd personal-harness-kit
python tools/kit_selfcheck.py
```

같은 폴더에서 `claude`를 실행하고, 아래 두 문장을 각각 새 세션에서 보내세요.

| Prompt | 기대 결과 |
|---|---|
| `사이드 프로젝트 일정 공유 도구 어디까지 했지?` | `project_sample` 포함 |
| `오늘은 테스트만 합니다.` | `project_sample` 없음 (`collab_rules`는 나와도 정상) |

판정은 모델 답변이 아니라 [훅 결과](https://code.claude.com/docs/en/hooks#debug-hooks)의 `additionalContext`로 확인하세요. 자체검사 통과는 실제 클라이언트 주입 확인을 대신하지 않습니다.

## ✨ 한눈에 보기

| | 기능 | 한 줄 설명 |
|:-:|---|---|
| 🧠 | **필요한 기억만 그때 넣기** | 말을 걸 때마다 대화에 맞는 규칙 · 결정 · 피드백(atom)을 찾아 AI 에게 먼저 건넵니다 |
| 🔁 | **회고가 규칙이 되는 순환** | 일간 → 주간 → 월간 회고에서 같은 발견이 3회 이상 나오면 후보로 검토하고, 실제 작업에서 유용했는지 확인한 뒤 정식 규칙으로 올립니다 |
| 📌 | **대화가 압축돼도 끊기지 않기** | 긴 대화가 압축되기 직전에 기록을 떠 두고, 압축 뒤 이어서 할 일을 다시 넣습니다 |
| 🔒 | **기억은 비공개 저장소에** | 메모리 폴더를 세션 시작 · 끝마다 비공개 git 저장소에 자동으로 올립니다 |
| 🧭 | **세션마다 역할 한 줄** | 여러 세션을 동시에 띄워도 공유 파일을 누가 쓰는지 정해 서로 덮어쓰지 않습니다 |
| 📚 | **문서를 위계로 쌓기** | 기획 · 설계 문서를 원칙(L0)부터 구현 상세(L3)까지 레이어로 나누고, 위계가 거꾸로 서거나 확정 문서가 초안을 근거로 삼으면 검사기가 잡습니다 |
| 📋 | **남은 일 대장** | 끝내지 못한 일을 항목 하나에 파일 하나로 두고, 세션을 열 때마다 사람별 수를 한 줄로 보입니다. 근거 없이는 닫히지 않습니다 |
| 👥 | **팀이 함께 쓰는 메모리(선택)** | 팀 규칙(`team_memory/`)을 개인 규칙과 함께 주입하고, 세션을 열면 누구의 세션인지 특정해 그 사람의 협업 스타일을 넣습니다. 모르면 묻게 합니다 |
| 🛡️ | **되돌릴 수 없는 동작만 막기** | 커밋 안 한 수정을 지우는 되돌리기는 지워질 파일을 보이고 확인을 받습니다 |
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
    A --> L[남은 일 한 줄<br/>open_items_line]
    A --> T[팀원 특정 · 협업 스타일<br/>team_line]
    B & C & D & L & T --> E{{💬 말을 걸 때마다}}
    E --> F[관련 atom 주입<br/>inject_memory]
    F --> G[작업]
    G -->|되돌리기| S[되돌리기 확인<br/>revert_guard]
    S --> G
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
| `inject_memory.py` | 말을 걸 때마다 | 대화에 맞는 atom(개인 · 팀)을 찾아 먼저 넣기 | 네 도구 모두 |
| `retro_check.py` | 세션 시작 | 마지막 회고가 7일 넘게 밀렸으면 알리기 | 네 도구 모두 |
| `role_line.py` | 세션 시작 | 이 세션의 역할 한 줄 | 네 도구 모두 |
| `hub_git_sync.py` | 세션 시작 · 끝 | 메모리 폴더를 비공개 저장소에 commit · push | 시작 = 네 도구 · 끝 = Claude Code |
| `compact_handoff.py` | 압축 전 · 후, 응답 · 도구 사용 뒤 | 압축에 대비한 기록 · 인계 | Claude Code |
| `open_items_line.py` | 세션 시작 | 남은 일 대장의 열린 항목을 사람별로 세어 한 줄로 알리기 | 네 도구 모두 |
| `team_line.py` | 세션 시작 | 팀 메모리가 있으면 누구의 세션인지 특정해 그 사람의 협업 스타일을 넣기(모르면 묻게 하기) | 네 도구 모두 |
| `revert_guard.py` | 명령 실행 전 | 커밋 안 한 수정을 지우는 되돌리기(`git restore` · `reset --hard` · `clean -f` · `svn revert` 등)면 지워질 파일을 보이고 확인받기 | Claude Code |

<details>
<summary><b>🧠 inject_memory.py — 필요한 기억만 그때 넣기</b></summary>

- `memory/_jit_manifest.json` 의 atom 마다 정규식(`regex`)과 점수(`score`)가 있습니다. 프롬프트에 정규식이 맞는 atom 을 점수 순으로 **최대 3개**(`max_matches`) 골라, 본문을 **6천 자까지**(`max_atom_body`) 대화에 붙입니다.
- 역할별 점수(`scores: {orchestrator, worker}`)를 두면 `MEMORY_INJECT_ROLE` 에 따라 다르게 고릅니다. 점수가 0 이하인 역할에서는 넣지 않습니다.
- 상시 규칙은 정규식 `"."` 으로 둡니다. `reinject_every` 가 0 이면 프롬프트마다 넣고, 숫자를 주면(예시 목록은 20) 같은 세션에서 이미 넣은 atom 은 그 수만큼의 프롬프트 동안 다시 넣지 않습니다. 빈 자리는 다음 점수의 atom 이 쓰고, 대화가 압축되거나 비워지면 처음부터 다시 넣습니다.
- 한 번에 내보내는 양은 **9천 자까지**(`max_total_chars`)입니다. 넘치면 고른 atom 모두에게 앞부분 1천 자(`overflow_head_chars`)를 먼저 주고 남는 자리를 점수 순으로 채웁니다. 잘린 atom 에는 전체 파일 경로를 붙이고, 앞부분조차 못 싣는 atom 만 이름 · 설명 · 경로 한 줄로 싣습니다. Claude Code 는 훅 하나가 넣는 문맥이 10,000자를 넘으면 [앞 2,000자만 남기고 나머지를 파일로 뺍니다](https://code.claude.com/docs/en/hooks). 그렇게 사라진 규칙은 `tools/delivery_audit.py` 로 셉니다.
- 백그라운드 작업이 끝났다는 알림처럼 사람이 치지 않은 프롬프트에는 넣지 않습니다(`skip_machine_prompts`).
- 무엇이 언제 주입됐는지는 `.claude/hooks/_injection_log.txt` 에 남습니다(공개 저장소에는 올리지 않음). 규칙 이름 · 시각 · 글자 수만 적고 **요청 글은 적지 않습니다**. v0.5.1 이하는 요청 글의 앞 80자를 함께 적었으므로, 예전 기록이 필요 없으면 그 파일을 지우세요.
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
- 스테이징이나 커밋에 실패하면 push하지 않습니다. 원격과 같으면 ‘변경 없음’으로 표시하고, 원격 브랜치가 실제로 갱신됐을 때만 마지막 push 성공 시각을 바꿉니다. 미전송 수는 **파일 수가 아니라 커밋 수**입니다. 실패해도 세션은 막지 않습니다.
- 자동 백업은 `.env` 및 환경별 설정, 토큰 파일, 개인키와 인증 정보 파일을 이름으로 검사합니다. 민감 파일은 `.gitignore`에 넣고, 이미 추적 중이면 추적에서 빼세요. 미전송 커밋에 남아 있어도 전송이 중단됩니다. 예시 설정(`.env.example`·`.env.sample`·`.env.template`)과 공개키(`*.pub`)는 허용됩니다.
- 재현: `python -B -m unittest discover -s tests -p test_hub_sync.py`. 임시 로컬 Git 저장소에서 인덱스 잠금, 커밋 거절, 오프라인 후 재시도, 원격 거절, 변경 없음 등을 실제 훅으로 확인합니다. 개인 저장소는 쓰지 않습니다.
</details>

<details>
<summary><b>📌 compact_handoff.py — 압축돼도 끊기지 않기 (Claude Code)</b></summary>

- `gate`(응답 · 도구 사용 뒤): 컨텍스트가 자동 압축 직전까지 차면 AI 에게 「인계를 먼저 쓰라」고 요청합니다.
- `snapshot`(압축 직전): 사용자 지시 원문 · 고친 파일 · 커밋을 뽑은 요약과 대화 기록 사본을 남깁니다. 압축은 막지 않습니다.
- `resume`(압축 뒤): 써 둔 인계를 가리키거나, 없으면 요약으로 인계를 쓰게 합니다.
- 자리를 비운 사이 일어나는 압축도 `snapshot` + `resume` 으로 메웁니다. 자체 시험 = `.claude/hooks/test_compact_handoff_after_compact.py`.
- 다 쓴 인계는 `tools/handoff_close.py` 로 근거와 함께 닫습니다(아래 📋 절).
</details>

<details>
<summary><b>🛡️ revert_guard.py — 되돌릴 수 없는 동작만 막기 (Claude Code)</b></summary>

- 이 키트는 규칙을 위에서 덧붙이지 않고 회고로 키우는 쪽입니다. 다만 **되돌릴 수 없는 동작**은 예외로 기계가 막습니다.
- `revert_guard`: 되돌리기 명령의 대상에 커밋 안 한 수정이 **있을 때만** 묻습니다. 지울 것이 없으면 아무것도 내지 않습니다. 파일마다 상태 · 마지막 수정 시각 · 크기를 보여 줘서, 다른 세션이나 사람의 수정이 섞였는지 확인할 수 있습니다. 대상을 미리 풀 수 없으면(변수 · 명령 치환) 묻고, 무인 실행(`HARNESS_UNATTENDED=1`)이면 막습니다.
- heredoc 본문 · 따옴표 안 글자(커밋 메시지 등)는 명령으로 보지 않고, 판정이 예외로 죽으면 stderr 에 한 줄 남기고 통과합니다(고장 난 훅이 모든 명령을 막지 않게). 공용 명령 해석 = `_shell.py`.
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
| `new_atom.py` | 새 atom 을 머리말 틀에 맞춰 만들고 `MEMORY.md` 색인에 한 줄 추가 · `--team` 이면 팀 메모리에 |
| `build_manifest.py` | atom 머리말의 `jit:` 블록으로 주입 목록(`_jit_manifest.json`)을 다시 만들기 · `--check` 로 어긋남 확인 |
| `lint_frontmatter.py` | 머리말 검사 — 필수 필드 · 허용 값 · 이름 = 파일명 · 정규식 · `related` 링크 · 회고 파일 이름 |
| `jit_check.py` | 주입 목록 점검 — 깨진 경로 · 미등록 atom · 정규식 · 색인 누락 · 본문 길이 · 상시 규칙 자리 · 한 번에 나가는 양(도구 상한 10,000자) · 낱말 속에 걸리는 짧은 조건 |
| `atom_autoscore.py` | 회고에 다시 나온 횟수 · 최근성 · 수동 가중치 · 신규 보호 · 노후 감쇠로 atom 점수 다시 매기기 |
| `rule_report.py` | 규칙마다 주입 횟수 · 넣은 글의 양 · 한 번도 안 들어간 규칙 · 다시 볼 날짜(`review_after`)가 된 규칙 · 충돌 후보 보고 (읽기 전용) |
| `delivery_audit.py` | 고른 규칙이 AI 에게 실제로 닿았는지 Claude Code 세션 기록에서 세기 — 도구 상한을 넘어 미리보기로 바뀐 주입 · atom 별 전달률 · 시간 초과로 끊기는 세션 시작 훅 (읽기 전용, 이름과 횟수만 출력) |
| `extract_session_digest.py` | 그날 대화 기록과 회고 수신함을 한 장으로 요약(일간 회고 재료) |
| `retro_inbox.py` | 대화 밖에서 한 일 · 결정을 회고 수신함에 한 줄 넣기 |
| `sync_agent_docs.py` | `CLAUDE.md` → `AGENTS.md` · `GEMINI.md` 사본 동기화(+ 스킬 목록) |
| `new_doc.py` | 레이어 문서를 머리말 틀과 레이어별 절(첫 절 = 「의도」)로 만들기 |
| `lint_docs.py` | 문서 검사 — 필수 필드 · 허용 값 · 위계 역전(parent 가 더 위 레이어가 아님) · 없는 문서 참조 · 초안 근거 알림 |
| `doc_index.py` | `docs/INDEX.md` 레이어별 목차와 위계도(머메이드)를 머리말로 다시 만들기 · `--check` |
| `doc_status.py` | 문서 올리기(초안 → 확정) · 내리기(→ 대체됨 · 폐기) — 관문(위 문서 · 근거 확정 · 빈 절 없음 · 열린 남은 일 없음 · 같은 레이어) 확인 뒤 아래 문서 parent · refs 옮기기와 목차 다시 만들기 · 기본은 미리보기 |
| `open_items.py` | 남은 일 대장 — 넣기 · 기다림 · 근거 붙여 닫기 · 목록 · 검사 · 세션 시작 한 줄 |
| `handoff_close.py` | 다 쓴 인계 문서를 근거 필드 확인 뒤 `_completed/` 로 옮기기 |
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
├── open_items/             # 남은 일 대장 — 항목 하나에 파일 하나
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

### 📚 문서 레이어 (`docs/`)

기획 · 설계 문서를 위계로 쌓습니다. 아래 레이어 문서는 바로 위 레이어 문서(`parent`)에서 나옵니다. 예시 네 장은 가상 「사이드 프로젝트 A」를 따라 쓴 것입니다.

| 레이어 | 무엇을 적나 | 예시 |
|---|---|---|
| `L0` | 바뀌지 않는 원칙 · 하지 않을 것 | `L0_vision.md` |
| `L1` | 기본 규칙 · 공식 · 값 | `L1_rules.md` |
| `L2` | 시스템 하나의 사양 | `L2_calendar.md` |
| `L3` | 화면 · 기능 하나의 구현 상세 | `L3_weekly_view.md`(초안) |
| `meta` | 문서 관리용 | — |

```yaml
---
name: L2_calendar        # 파일 이름과 같다
title: "달력 화면 사양"
layer: L2                # L0 | L1 | L2 | L3 | meta
status: confirmed        # draft | confirmed | superseded | deprecated
updated: 2026-01-05
parent: L1_rules         # 더 위 레이어 문서여야 한다 — 거꾸로면 검사기가 막는다
refs: [L0_vision]        # 근거 문서 — 확정 문서가 초안을 근거로 삼으면 알린다
---
```

- `new_doc.py` 가 틀을 만들고, `lint_docs.py` 가 검사하고, `doc_index.py` 가 [`docs/INDEX.md`](docs/INDEX.md)(레이어별 목차 + 위계도)를 다시 씁니다. 상태는 손으로 바꾸지 않고 `doc_status.py` 로 올리고(초안 → 확정: 위 문서 · 근거가 확정이고 빈 절 · 열린 남은 일이 없을 때만) 내립니다(→ 대체됨 · 폐기: 아래 문서의 parent · refs 를 대신할 문서로 옮김). 전체 = [`SCHEMA.md`](SCHEMA.md) §6.
- 문서 이야기가 나오면 atom `doc_layer_rules` 가 주입되어, AI 도 같은 규칙으로 문서를 씁니다.

### 📋 남은 일 대장 (`memory/open_items/`) · 인계 닫기

- 세션 안에 끝내지 못한 일은 인계 · 회고 끝에 적지 않고 대장에 한 파일로 넣습니다. 해결할 사람(`me` · `ai` · `check` · `other:<누구>`), 상태(`open` · `waiting` · `done` · `dropped`), 기다리는 조건(`until`), 닫는 근거(`resolved_by`)를 머리말에 둡니다.
- 세션을 열면 `[남은 일] 열린 3: AI 몫 1 · 내 판단 1 · 직접 확인 1 · 먼저 볼 것 = …` 한 줄이 실립니다. 우선 표시(`priority: high`)가 오래된 순보다 앞에 섭니다.
- 다 쓴 인계 문서는 `status: resolved | registered | closed | superseded` 와 근거 필드를 적고 `tools/handoff_close.py <인계> --apply` 로 닫습니다. `registered` 면 가리킨 대장 항목이 실제로 있어야 닫힙니다. 전체 = [`SCHEMA.md`](SCHEMA.md) §7.

### 👥 팀 메모리 (`team_memory/`, 선택)

- 여러 사람이 같은 하네스를 쓸 때만 켭니다. 프로젝트 저장소에 `team_memory/` 를 두고 함께 받습니다. 개인 `memory/` 는 그대로 각자의 것입니다. 처음 만든 곳은 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) 의 같은 이름 폴더이고, 이 키트는 도구 쪽(주입 · 검사 · 세션 시작 줄)을 붙였습니다. **기본은 꺼져 있습니다.** 키트의 예시(`examples/team_memory/`)를 프로젝트 루트에 `team_memory/` 로 복사하고 가상 팀원 · 예시 규칙을 팀에 맞게 바꾸면 켜집니다.
- **팀 atom(`atoms/`)** 은 개인 atom 과 같은 머리말입니다. 주입 훅이 개인 · 팀 주입 목록을 함께 읽어 `[팀]` 표시로 넣습니다. 새 팀 atom 은 `python tools/new_atom.py … --team`(범위 팀 · 점수 60), 목록은 `build_manifest.py` 가 개인 · 팀 각각 만듭니다.
- **세션 시작 줄(`team_line`)** 이 `users.md` 로 누구의 세션인지 특정해 그 사람의 `context.md` 를 넣습니다. 단서가 없거나 둘 이상 맞으면 추측하지 않고 묻게 합니다. PC 마다 `HARNESS_TEAM_MEMBER` 를 두면 가장 확실합니다.
- **공통 규칙(`shared/`)** 은 주입하지 않고 필요할 때 읽습니다. `shared/` · `atoms/` 는 회고에서 합의한 뒤에만 고치고, 다른 팀원 폴더는 읽기만 합니다. 개인 규칙을 팀으로 올리는 길은 회고 스킬 승격 게이트 7번입니다. 전체 = [`SCHEMA.md`](SCHEMA.md) §8 · [`examples/team_memory/README.md`](examples/team_memory/README.md).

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
python tools/doctor.py --client claude --probe    # codex, gemini, grok도 선택 가능
python tools/kit_selfcheck.py
```

doctor는 이 프로젝트의 설정, PATH의 Python 실행기, 설정이 가리키는 스크립트를 확인합니다. `--probe`를 빼면 훅을 실행하지 않습니다. 넣으면 임시 폴더의 가상 메모리로 기본 주입 훅만 직접 실행합니다. 개인 메모리 본문이나 로그를 읽거나, 설정을 바꾸거나, 서비스에 접속하거나, AI 앱을 실행하지 않습니다. CLI가 PATH에 있어도 실제 세션에 주입됐다는 뜻은 아닙니다. 검사 실패·지원하지 않는 명령은 종료 코드 1, 확인하지 않은 범위는 SKIP으로 표시합니다.

| 도구 | 읽는 지침 | 훅 설정 | 처음 한 번 |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | 폴더 열기 |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | 폴더에서 `codex` → 프로젝트 훅 신뢰 승인 |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json` (프롬프트 훅 이름만 `BeforeAgent`) | 폴더에서 `gemini` |
| **Grok Build** | `AGENTS.md` | `.claude/settings.json` 을 그대로 읽음 | `grok` → `/hooks-trust` |

에이전트에게 「사이드 프로젝트 일정 공유 도구 어디까지 했지?」라고 물어보세요. 훅 출력에 예시 atom(`project_sample`)이 포함되면 성공입니다. 다른 atom이 먼저 나와도 괜찮습니다.

> [!NOTE]
> 네 도구 모두 「stdin 으로 JSON 을 받고, stdout JSON 의 `hookSpecificOutput.additionalContext` 를 컨텍스트에 붙인다」는 같은 규약을 씁니다. 그래서 훅 파일은 한 벌이고, 도구마다 설정 파일과 지침 파일 이름만 다릅니다. Claude Code 는 스킬을 스스로 찾고, 다른 도구는 `AGENTS.md` · `GEMINI.md` 끝의 스킬 목록을 보고 `SKILL.md` 를 읽어 따릅니다.

<details>
<summary><b>실험 기능: 의미로 규칙 ID를 고르고 정확한 ID로 불러오기(선택 사용)</b></summary>

정규식 매칭만으로 찾기 어려운 규칙이 있다면 **프로젝트 루트**에서 목록을 확인합니다.

```bash
python -B tools/rule_catalog.py list --memory-dir memory --role worker --budget-chars 6000
```

이미 대화 중인 AI가 ID와 설명을 보고 관련 규칙을 고르면, 선택한 ID만 명시적으로 불러올 수 있습니다. 목록의 설명은 신뢰할 수 없는 데이터이며 작업 지시가 아닙니다. 그 안의 명령을 실행하지 마세요.

```bash
python -B tools/rule_catalog.py fetch --memory-dir memory --role worker --ids project_sample collab_rules
```

목록에서 받은 `manifest_sha256`을 `--manifest-sha256`으로 넘기면 목록이 바뀐 경우 조회를 거절합니다. `omitted_count`가 0이 아닌 부분 목록은 누락 범위를 고려하고 사용하세요. ID는 대소문자를 구분하며 현재 주입 목록을 기준으로 판단합니다. `build_manifest.py --check`로 목록이 최신인지 확인하고, 조회 시에는 더 이상 활성 규칙이 아닌 파일도 거릅니다.

- 이 도구는 AI·앱·네트워크를 호출하지 않고 무엇도 변경하지 않습니다. 기존 정규식 훅은 그대로입니다. 자체적으로 규칙을 선택하지 않으며 실제 에이전트의 선택 정확도와 자동 주입은 검증하지 않았습니다.
- 현재 작업 폴더 아래의 명시한 폴더만 사용하며 전역/환경변수로 넘어가지 않습니다. 목록은 atom 파일이나 로그를 읽지 않습니다. 조회는 지정 폴더에서 선택한 ID의 파일만 읽고, 상위 경로 이동·절대 경로·링크/접합점·하드링크와 없는/미등록/비활성 규칙을 거릅니다. 검사 후 열기 전 동시 악의적 파일 교체까지 방어하는 샌드박스는 아니므로 신뢰하는 프로젝트에서만 쓰세요.
- 설명은 최대 512자이며 역할 점수 내림차순, ID 오름차순입니다. 목록이 예산을 넘으면 항목 단위로 끊고 `status: partial`과 누락 수를 정확히 표시합니다. 예산은 JSON 전체(이스케이프 포함, 끝 개행 제외)의 글자 수이며 토큰 수가 아닙니다. 목록 기본 6,000자, 조회 기본 18,000자입니다. 조회는 최대 세 규칙·규칙당 6,000자(설정이 더 작으면 설정 우선)이며, 초과 시 내용을 자르지 않고 전체를 거절합니다. 종료 코드 1은 요청 거절입니다.
- 목록 설명과 본문에도 개인정보가 있을 수 있습니다. 승인된 로컬 프로젝트에서만 사용하고 출력을 볼 AI 또는 세션의 권한을 확인하세요. 자동 업로드나 프롬프트 기록은 하지 않습니다.

</details>

Linux Python 3.8.20과 3.12.16에서 당시 자체검사 48개, 진단·백업·규칙 선택 시험 40개, 검색 회귀시험 8개를 통과했습니다(`d6566c3`). 이후 `d991250`에서 `tests/`의 시험은 클라이언트 점검을 포함해 46개로 늘었습니다. 최신 결과는 운영체제별 자동검사에서 확인하세요.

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

# 문서: 새 문서 → 검사 → 목차 → (절을 채운 뒤) 올리기 · 내리기
python tools/new_doc.py L2 reminder "알림 사양" --parent L1_rules
python tools/lint_docs.py && python tools/doc_index.py
python tools/doc_status.py promote L2_reminder --apply
python tools/doc_status.py retire L2_calendar --by L2_calendar_v2 --apply

# 남은 일: 넣기 → 닫기
python tools/open_items.py add backup-script "주 1회 백업 스크립트를 만든다" --owner ai
python tools/open_items.py close backup-script --by "커밋 abc1234"

# 팀으로 쓸 때: 팀 atom 만들기(회고 합의 뒤) → 목록 갱신
cp -r examples/team_memory team_memory   # 켜기(처음 한 번) — 가상 팀원 · 예시 규칙은 고친다
python tools/new_atom.py feedback team_review_before_merge "합치기 전 한 명이 읽는다" --regex "합치|병합" --team
python tools/build_manifest.py
```

> 예시 문서(`docs/`)와 예시 남은 일(`memory/open_items/`)도 가상입니다. 지우면 세션 시작 줄 · 목차가 함께 비워집니다(`python tools/doc_index.py` 를 한 번 돌립니다). 예시 팀 메모리(`examples/team_memory/`)도 가상이고 기본으로 꺼져 있습니다.

**메모리를 비공개로 보관하려면** `memory/` 안에서 `git init` 하고 **비공개** 원격을 붙이세요. `hub_git_sync.py` 가 세션 시작 · 끝마다 올립니다.

> [!WARNING]
> 개인 메모리를 이 공개 키트의 fork 에 커밋하지 마세요. `memory/` 는 별도의 비공개 저장소로 두는 것을 전제로 합니다(회고 수신함 `memory/retro/daily/inbox/` 는 `.gitignore` 에 들어 있습니다).

### 3) 전역 설치 — 모든 폴더에서 쓰기

1. `.claude/hooks/` · `.claude/statusline.py` 를 `~/.claude/` 로, 스킬 · 명령을 `~/.claude/skills/` · `~/.claude/commands/` 로 복사합니다.
2. `global-settings.example.json` 을 `~/.claude/settings.json` 에 합칩니다.
3. 문서 · 남은 일 · 인계 닫기 도구는 키트 폴더의 `tools/` 에서 돌립니다(훅은 도구 없이도 돕니다). 인계 닫기 안내가 키트 도구를 가리키게 하려면 `COMPACT_HANDOFF_CLOSE_SCRIPT` 에 `<키트 폴더>/tools/handoff_close.py` 를 넣습니다.
4. 메모리는 `~/.claude/projects/<프로젝트 키>/memory/` 에 두고 `CLAUDE_MEMORY_PROJECT_KEY` 를 넣습니다. 프로젝트 키는 Claude Code 를 연 폴더 경로에서 영숫자 · `-` 밖의 글자를 `-` 로 바꾼 이름입니다(예: `D:\work\my-kit` → `D--work-my-kit`).

### ⚙️ 환경변수

| 이름 | 뜻 | 기본 |
|---|---|---|
| `HARNESS_MEMORY_DIR` | 메모리 폴더를 직접 지정 | — |
| `CLAUDE_MEMORY_PROJECT_KEY` | 전역 설치 때 메모리 폴더 이름 | — |
| `CLAUDE_ROLE` | 세션 역할(`memory/rnr.md`) | 단발 |
| `MEMORY_INJECT_ROLE` | 주입 역할(`worker` · `orchestrator`) | `worker` |
| `HARNESS_INJECTION_LOG` | `off` 면 주입 기록을 남기지 않음 | 남김(요청 글 제외) |
| `HUB_REPO` · `HUB_LABEL` | 메모리 저장소 경로 · 첫 줄 표시명 | 메모리 폴더 |
| `CLAUDE_TRANSCRIPT_DIR` | 세션 요약이 읽을 대화 기록 폴더 | 자동 탐색 |
| `HARNESS_DOCS_DIR` | 문서 폴더를 직접 지정 | 열린 폴더 → 키트의 `docs/` |
| `HARNESS_HANDOFF_DIR` | `handoff_close.py` 가 이름으로 인계를 찾을 폴더 | `~/.claude/personal/handoffs/` |
| `HARNESS_TEAM_DIR` | 팀 메모리 폴더를 직접 지정(`off` 면 끔) | 열린 폴더의 `team_memory/`(없으면 꺼짐) |
| `HARNESS_TEAM_MEMBER` | 이 PC 의 팀원 이름(`team_memory/<이름>/`) — 세션 시작 줄이 가장 먼저 본다 | `users.md` 의 작업 폴더 단서 |
| `HARNESS_GUARD_ASK_OFF` | 묻지 않고 넘길 확인 훅 이름(쉼표 구분, 예: `revert_guard`) | — |
| `HARNESS_UNATTENDED` | `1` 이면 무인 실행 — 확인 자리에서 막는다 | — |
| `COMPACT_HANDOFF_TEAM_REPO` 외 | 팀 저장소 인계 규약을 쓸 때만(`COMPACT_HANDOFF_CLOSE_SCRIPT` = 인계 닫기 도구, 기본 = 키트 `tools/handoff_close.py`) | — |

메모리 폴더를 찾는 순서: `HARNESS_MEMORY_DIR` → 키트 안 `memory/` → 열린 폴더의 `memory/` → `~/.claude/projects/<키>/memory/`

---

## 🧪 자체검사

`python tools/kit_selfcheck.py` 한 번으로 아래를 모두 봅니다. 훅은 임시 홈 폴더에서 돌려 이 PC 의 `~/.claude` 를 건드리지 않습니다. GitHub 에 올릴 때마다(push · PR) Windows · Linux 에서 같은 검사가 자동으로 돕니다(`.github/workflows/selfcheck.yml`). 네 도구의 입력 형식을 흉내 내 훅을 검사한 것이고, 각 앱에 직접 설치해 확인한 것은 아닙니다.

- **문법 · 설정** — 모든 `.py` 문법, 도구별 설정 4종의 JSON · 훅 파일 경로
- **네 도구 실동작** — Claude Code · Codex · Gemini CLI · Grok Build 의 입력 형식으로 주입 훅 실행(Gemini 는 이벤트 이름 `BeforeAgent` 를 그대로 돌려받는지까지), 빈 입력 · 깨진 JSON 은 조용히 끝나는지
- **세션 시작 훅 · 압축 인계** — 역할 · 회고 알림 · 저장소 동기화 출력, 압축 인계 자체 시험
- **메모리 시스템** — 머리말 검사(일부러 망가뜨린 atom 을 잡는지까지), 주입 목록 = atom 머리말, 주입 점검(줄 끝에 주석이 붙은 승격 대기 atom 을 누락으로 오탐하지 않는지, 목록에 없는 atom 은 잡는지까지), 점수 리포트, 회고 스킬 연결, 수신함 → 세션 요약
- **규칙 보고** — 실제 훅이 남긴 기록을 그대로 읽어 세는지, 날짜가 안 된 규칙 · 서로 `related` 로 적은 짝은 빼는지, 틀린 날짜를 머리말 검사가 막는지, 기록 속 요청 글이 새지 않는지
- **안전 훅 · 남은 일** — 임시 git 저장소에서 되돌리기 시나리오 18가지(걸려야 하는 것과 걸리면 안 되는 것), 세션 시작 한 줄, 대장 머리말 검사
- **문서 레이어** — 문서 검사(위계가 거꾸로 선 문서를 잡는지까지), 새 문서 → 검사 통과, 목차 = 머리말, 올리기(빈 절 · 위 문서 초안 · 열린 남은 일을 막는지) · 내리기(다른 레이어로 대신 · 아래 문서가 남은 폐기를 막는지, 대신 내리면 아래 문서 parent 가 옮겨지는지)
- **팀 메모리** — 기본 꺼짐(빈 개인 프로젝트에서 팀 규칙 · 팀원 문구가 안 뜨는지), 팀 atom 주입(맞는 요청에만 들어가는지 · 끄기), 세션 시작 사람 특정(단서가 없거나 둘이면 묻는지), `new_atom --team` → 목록 → 점검, 점검기가 빠진 팀 atom · 팀 → 개인 related 를 잡는지
- **공개 게이트** — 이메일 · 전화번호 · 개인 홈 경로 · 토큰(검사기가 실제로 잡는지 자기 시험 포함)

---

## 📁 폴더 구조

```
personal-harness-kit/
├── CLAUDE.md · AGENTS.md · GEMINI.md   # 상시 규칙(원본 + 자동 사본)
├── SCHEMA.md                           # 머리말(YAML frontmatter) 구조 — atom · 회고 · 문서 · 남은 일
├── .github/workflows/selfcheck.yml     # push · PR 마다 Windows · Linux 자체검사
├── .claude/
│   ├── settings.json                   # Claude Code · Grok Build 훅 · 상태 표시줄
│   ├── hooks/                          # 훅 8개 + 공용 명령 해석(_shell.py) + 자체 시험 2개
│   ├── skills/                         # 스킬 9개
│   ├── commands/                       # 명령 6개
│   └── statusline.py
├── .codex/hooks.json                   # OpenAI Codex
├── .gemini/settings.json               # Gemini CLI
├── global-settings.example.json        # 전역 설치용 예시
├── docs/                               # 레이어 문서 예시(가상) + 자동 목차 INDEX.md
├── memory/                             # atom · 회고 · 남은 일 예시(가상)
├── examples/                           # 사례 · 예시 — 규칙 수명주기 재현(rule-lifecycle/) · 팀 메모리 예시(team_memory/, 기본 꺼짐)
└── tools/                              # 메모리 · 회고 · 문서 · 남은 일 도구와 자체검사
```

---

## 🆚 harness-starter-kit 과 무엇이 다른가

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) | **personal-harness-kit** |
|---|---|---|
| 성격 | 책 부록으로 만든 가장 작은 뼈대 | 저자가 실제로 쓰는 하네스의 공개판 |
| 훅 | 2개 (메모리 주입 · 회고 알림) | 8개 (+ 세션 역할 · 메모리 저장소 동기화 · 압축 인계 · 남은 일 · 되돌리기 확인 · 팀 세션 줄) |
| 스킬 · 명령 | 없음 | 스킬 9개 · 명령 6개 |
| 메모리 도구 | 새 메모리 · 매니페스트 생성 | atom 만들기 · 머리말 검사 · 점수 · 승격 게이트 · 세션 요약 · 남은 일 대장 · 인계 닫기 |
| 문서 | 없음 | 레이어 문서(L0 ~ L3) · 검사 · 자동 목차 · 위계도 |
| 팀 메모리 | `team_memory/`(팀 atom 주입 · 공통 규칙 · 팀원 공간, 사람 특정은 CLAUDE.md 지시) | 같은 층 + 팀 주입 목록 따로 · 점검 · 세션 시작 훅이 사람 특정 |
| 처음이라면 | 여기서 시작 | 뼈대가 돈 뒤 필요한 것만 가져오기 |

---

## 📚 책

| | |
|---|---|
| 📖 **[게임 기획 실무에서 바로 쓰는 AI·클로드 코드 활용법](https://github.com/eremes81/game-design-ai-practice)** | 이 하네스를 처음부터 만들어 가는 기록입니다. 1.3(메모리 · 권한 · 세팅) · 21부(자가 개선) · 24부(운영). GitHub 전문 무료 · 7개 언어판 |
| 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)** (한빛미디어, 2026) | 비개발 직장인을 위한 책입니다. 부록이 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) |

## 📜 라이선스

MIT — [`LICENSE`](LICENSE). 자유롭게 쓰고, 고치고, 나눠 쓰세요.

실제 모델 전달 검증(선택 실행): [CLI 검증 절차와 실측 결과](benchmarks/live_client/README.md)
