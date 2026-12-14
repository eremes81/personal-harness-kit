# 공통 규칙 · 작업 흐름

> `shared/` = 팀 전원 공통. 필요할 때만 읽는다(항상 싣지 않는다).
> 이 파일은 예시다. 팀에 맞게 바꿔 쓴다.

## 개인 규칙 → 팀 규칙

```
개인 발견 → 내 memory/ 의 승격 대기 atom → 써 보고 승격 → 여러 사람에게 쓸모 확인 → 회고 합의 → 팀 atom · shared/
```

- 좋은 규칙도 먼저 내 `memory/` 나 `team_memory/<내 이름>/notes.md` 에 둔다.
- 여러 사람에게 되풀이해 쓸모가 확인되면 회고에서 팀으로 올린다: `python tools/new_atom.py <type> <이름> "<한 줄>" --team --regex "<조건>"` → `python tools/build_manifest.py`.
- 팀 atom 은 개인 atom 보다 점수를 조금 높게 둔다(기본 60). 상시 규칙(점수 100)보다는 낮게 둔다.

## 남은 일 · 인계

- 팀원에게 넘길 일은 그 사람 이름으로 남은 일 대장에 넣는다(`--owner other:<이름>`).
