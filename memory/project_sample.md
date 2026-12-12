---
name: project_sample
description: "가상 프로젝트 「사이드 프로젝트 A」(일정 공유 웹 도구) — 목표 · 결정 · 진입 파일 (키트 예시)"
scope: 개인
metadata:
  node_type: memory
  type: project
  originSessionId: <세션 ID>
  modified: 2026-01-05T00:00:00.000Z
jit:
  regex: "사이드 프로젝트|프로젝트 A|일정 공유|달력|SQLite"
  score: 70
  scores: {orchestrator: 50, worker: 75}
created: 2026-01-05
manual_weight: 0
---

# 사이드 프로젝트 A (가상 예시)

> 키트 설명용 가상 atom 이다. 실제 프로젝트 하나를 이 꼴로 적는다.

## 한 줄 요약

소모임이 쓰는 일정 공유 웹 도구. 1인 개발, 주말 작업.

## 진입

- 작업 폴더: `<작업 폴더>/side-project-a/`
- 새 세션은 그 폴더의 `NEXT_SESSION.md` 맨 위 블록부터 읽는다.

## 결정 (최신이 위)

| ID | 날짜 | 결정 | 근거 |
|---|---|---|---|
| D2 | 2026-01-05 | 저장소는 로컬 SQLite 로 시작 | 사용자 10명 이하, 서버 비용 0 |
| D1 | 2026-01-03 | 화면은 목록 · 달력 두 개만 | 첫 배포 범위를 줄여 2주 안에 끝내기 |

## 남은 일

- 달력 화면 주간 보기
- 백업 스크립트(주 1회)

## 주의

- 일정 데이터에는 다른 사람 이름이 들어간다 → 공개 저장소에 올리기 전 민감어 grep.
