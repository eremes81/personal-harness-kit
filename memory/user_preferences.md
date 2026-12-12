---
name: user_preferences
description: "사용자 정보 · 협업 선호(가상 예시) — 역할 · 언어 · 보고 형식 · 확인 질문 기준"
scope: 공통
metadata:
  node_type: memory
  type: user
  originSessionId: <세션 ID>
  modified: 2026-01-05T00:00:00.000Z
jit:
  regex: "선호|말투|존대|보고 형식|확인 질문|사용자 정보|협업"
  score: 90
  scores: {orchestrator: 85, worker: 90}
created: 2026-01-05
manual_weight: 0
---

# 사용자 정보 & 선호 (가상 예시)

> 키트 설명용 가상 atom 이다. 이름 · 연락처 · 주소처럼 세션에 필요 없는 개인 정보는 적지 않는다.

## 기본

- **호칭:** 사용자
- **직무:** 기획자(가상), 사이드 프로젝트 1인 개발
- **언어:** 한국어 · 존대말. 외국어가 필요하면 영어.
- **시간대:** 로컬 시간대 기준으로 날짜 · 시각을 말한다.

## 협업 선호

- **실행 우선:** 되돌릴 수 있는 작업은 묻지 않고 하고 나서 보고한다.
- **물어볼 것:** 외부 발송 · 공개 · 삭제처럼 되돌리기 어려운 동작만.
- **보고:** 변경 요약 표로 끝낸다. 긴 설명은 요청할 때만.
- **완주:** 시작한 작업은 중간 보고 없이 끝까지 한다.

## 도구 환경

- OS: Windows · 셸: PowerShell / Git Bash
- 메모 · 회고: `~/.claude/projects/<프로젝트 키>/memory/`
