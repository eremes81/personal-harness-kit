# team_memory — 팀이 함께 쓰는 메모리 (선택 층 · 예시)

> **이 폴더는 예시라 그대로는 쓰이지 않는다(기본 꺼짐).** 도구 · 훅은 키트 안의 예시를 찾지 않는다.
> 켜려면 이 폴더를 프로젝트 루트에 `team_memory/` 로 복사하고, 가상 팀원(`member-a`) · 예시 팀 atom 둘 · `shared/` 를 팀에 맞게 바꾼 뒤
> `python tools/build_manifest.py` 를 돌린다. 복사하지 않고 시험만 하려면 `HARNESS_TEAM_DIR=examples/team_memory`.

개인 `memory/` 가 「나 혼자의 규칙」이라면, `team_memory/` 는 **팀 전원이 함께 쓰는 규칙**이다.
혼자 쓸 때는 필요 없다. 여러 사람이 같은 하네스를 쓰기 시작하면 이 폴더를 프로젝트 저장소에 두고 함께 나눈다.
머리말 꼴과 검사는 [`SCHEMA.md`](../../SCHEMA.md) §8 이 정본이다. 처음 만든 곳은 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) 의 같은 이름 폴더다.

## 개인 memory 와 무엇이 다른가

| | `memory/` (개인) | `team_memory/` (팀) |
|---|---|---|
| 누가 고치나 | 나 혼자 | **회고에서 합의한 뒤에만** |
| 어디에 두나 | 내 PC · 비공개 메모리 저장소 | 프로젝트 저장소(팀원 모두가 받는 곳) |
| 적용 범위 | 나 | 팀 전원 |
| 예시 | 내 답변 취향 | 커밋 메시지 규칙, 용어 |

## 구조

```
team_memory/
├── README.md                  # 이 파일
├── users.md                   # 팀원 명부 — 세션 시작 훅이 사람을 특정하는 표
├── _jit_manifest.json         # 팀 주입 목록 (tools/build_manifest.py 가 만든다, 손으로 고치지 않는다)
├── atoms/                     # 팀 atom — 개인 atom 과 같은 머리말, 개인 것과 함께 자동 주입
├── shared/                    # 팀 공통 규칙(커밋 · 작업 흐름 · 용어) — 필요할 때 읽는다
├── _template/                 # 새 팀원 틀(context.md · notes.md)
└── <이름>/                    # 팀원별 공간 — 협업 스타일(context.md) · 메모(notes.md)
```

## 두 가지 원칙

1. **`shared/` · `atoms/` 는 회고에서 합의한 뒤에만 고친다.** 한 사람이 조용히 바꾸면 나머지는 옛 규칙으로 일한다.
2. **남의 폴더(`<이름>/`)는 읽기만 한다.** 참고는 하되 고치지 않는다.

## 어떻게 도나

| 무엇 | 언제 | 하는 일 |
|---|---|---|
| `inject_memory.py`(훅) | 말을 걸 때마다 | 개인 주입 목록과 팀 주입 목록을 함께 읽어 맞는 atom 을 넣는다. 팀 것은 `[팀]` 이 붙는다 |
| `team_line.py`(훅) | 세션 시작 | `users.md` 로 사람을 특정해 그 사람의 `context.md` 를 넣는다. 모르면 「묻는다」 한 줄만 |
| `new_atom.py --team` | 팀 규칙을 올릴 때 | `atoms/` 에 팀 atom 을 만든다(범위 = 팀, 기본 점수 60) |
| `build_manifest.py` | atom 을 바꾼 뒤 | 개인 · 팀 주입 목록을 각각 다시 만든다 |
| `lint_frontmatter.py` · `jit_check.py` | 점검 | 팀 atom 머리말과 팀 주입 목록도 함께 본다 |

팀 폴더는 열린 프로젝트(또는 현재 폴더)의 `team_memory/` 만 찾는다. 없으면 팀 층은 꺼진 채로 둔다(개인 모드). 다른 곳에 두려면 `HARNESS_TEAM_DIR`, 있어도 끄려면 `HARNESS_TEAM_DIR=off`.

## 점수

팀 atom 은 개인 atom(기본 50)보다 조금 높은 60 을 기본으로 둔다. 상시 규칙(`collab_rules`, 100)보다는 낮게 둬서, 팀 atom 이 늘어도 상시 규칙이 주입 자리(기본 3개)에서 밀려나지 않게 한다. `jit_check.py` 의 크라우딩 점검이 개인 · 팀을 합쳐 이것을 본다.
