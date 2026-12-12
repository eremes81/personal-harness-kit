메모리를 관리합니다.

사용자의 요청: $ARGUMENTS

## 사용법
- `/memory show` 또는 `/memory` - 현재 메모리 전체 보기
- `/memory search 키워드` - 메모리에서 키워드 검색
- `/memory add 내용` - 메모리에 새 항목 추가
- `/memory update 파일명 내용` - 특정 메모리 파일 업데이트
- `/memory files` - 메모리 파일 목록 보기

## 메모리 경로
- 메인: 메모리 폴더의 `MEMORY.md` — 키트 폴더면 `memory/`, 전역 설치면 `~/.claude/projects/<프로젝트 키>/memory/` (찾는 순서 = `tools/frontmatter.py`)
- 상세 파일들: 같은 폴더의 `*.md` 파일들

## 동작
1. `$ARGUMENTS`가 비어있으면 MEMORY.md 내용을 보여줍니다
2. `show` - MEMORY.md와 관련 파일 목록을 보여줍니다
3. `search 키워드` - 모든 메모리 파일에서 키워드를 Grep으로 검색합니다
4. `add 내용` - 적절한 메모리 파일에 내용을 추가합니다 (기존 항목과 중복 체크). 새 atom 이면 `python tools/new_atom.py` → `python tools/build_manifest.py` (머리말 = `SCHEMA.md`)
5. `files` - 메모리 폴더의 파일 목록과 각 파일 설명을 보여줍니다
6. `update 파일명 내용` - 해당 파일을 찾아서 업데이트합니다

한국어로 응답하세요.
