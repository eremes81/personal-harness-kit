비공개 메모리 저장소를 점검 · 동기화합니다.

사용자의 요청: $ARGUMENTS

## 구조 (정본은 하나, 쓰는 곳도 하나)
- **정본** = 메모리 폴더를 작업본으로 둔 **비공개** git 저장소(`memory/` 안에서 `git init` + 비공개 원격).
- **쓰는 곳** = 한 PC 한 곳. 훅 `.claude/hooks/hub_git_sync.py` 가 세션 시작(startup · resume) · 끝에 commit → fetch → push 한다. **pull/rebase 없음.** 원격이 앞서 있으면 push 하지 않고 경보.
- **결과는 세션 시작 첫 줄**(`[허브 <표시명>] …`, 표시명 = 환경변수 `HUB_LABEL`)에 나온다. ⚠가 있으면 첫 응답에서 사용자에게 한 줄로 알린다.
- 회사 기밀 · 백업 파일은 `.gitignore` 로 추적에서 뺀다.

## 사용법
- `/sync` 또는 `/sync status` — 상태 점검
- `/sync run` — 지금 즉시 동기화

## status — 「조용함」을 믿지 않는다
```
M=<메모리 폴더>            # 키트 폴더면 memory, 전역 설치면 ~/.claude/projects/<프로젝트 키>/memory
cat $M/.git/hub_state.json
git -C $M fetch -q
git -C $M status -sb
git -C $M rev-list --count HEAD..origin/main     # 0 이어야 정상
gh repo view <계정>/<저장소> --json visibility     # PRIVATE 이어야 정상
```
판정: `unpushed` 가 0이 아니거나 `last_result` 에 ⚠ → run. `HEAD..origin/main` 이 0이 아니면 **이 PC 가 모르는 커밋이 원격에 있다** — 자동으로 고치지 말고 `git log HEAD..origin/main` 을 보여 주고 사용자 판단을 받는다.

## run
```
python .claude/hooks/hub_git_sync.py start
```
출력 한 줄을 그대로 보고한다.

## 하지 않는 것
- 다른 PC 에 같은 저장소를 클론해 두 곳에서 쓰지 않는다(정본이 둘이 되면 충돌 · 데이터 손실).
- `git pull --rebase`, `git push --force`, 이력 재작성은 사용자 지시 없이 하지 않는다.
- 메모리 저장소를 공개 저장소에 붙이지 않는다.

한국어 존대말로 응답하세요.
