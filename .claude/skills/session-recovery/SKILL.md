---
name: session-recovery
description: 끊긴 Claude Code 세션(Remote Control 포함)을 새 세션이 이어받는 절차 — 최근 트랜스크립트에서 사용자 발화·압축 요약·마지막 보고를 뽑고, 살아 있는 세션·교환 파일을 확인하고, 단절 원인을 Windows 이벤트 로그로 확정한다. 「세션 끊겼어」「이전 세션 복구해」「파악해서 이어받아」 류 요청에 진입. (08-31·09-01·09-23 세 번 일회용으로 짠 것을 승격)
---

# session-recovery — 끊긴 세션 복구

## 0. 원칙
- **복구 = 「무엇을 하다 끊겼나」 + 「미완이 무엇인가」 + 「왜 끊겼나」** 셋을 한 보고에. 원인 없이 「복구됐다」로 끝내지 않는다.
- 이전 세션이 「미도착·미확인」이라 적은 것은 **채널을 다시 열어 본다**(실제 사고 뒤 추가).
- 하네스 작업 목록(백그라운드 셸·에이전트)도 본다. 프로세스 목록만으로 「없음」 판정 금지.

## 1. 트랜스크립트 찾기
```bash
ls -lt --time-style=+%Y-%m-%d_%H:%M ~/.claude/projects/*/*.jsonl | head -10
```
현재 세션 ID는 시스템 프롬프트의 scratchpad 경로에 있다. 그것을 빼고 마지막 수정이 가장 최근인 것이 끊긴 세션. 여러 개가 같은 시각에 멈췄으면 **PC 쪽 원인**(재부팅·절전)을 먼저 의심.

## 2. 발화·요약 추출
```bash
export PYTHONIOENCODING=utf-8   # cp949 인코딩 오류 방지
python ~/.claude/skills/session-recovery/extract_transcript.py <jsonl> user   # 사용자 발화 시계열
python ~/.claude/skills/session-recovery/extract_transcript.py <jsonl> all    # + 어시스턴트 텍스트·툴 호출명
```
- `user` 출력에서 **「This session is being continued…」 압축 요약**을 찾아 전문을 읽는다(가장 밀도 높은 상태 기록). 시각으로 잡아 python으로 그 줄만 출력.
- 마지막 어시스턴트 텍스트 = 마지막 보고. `stop_reason=end_turn`이면 세션 오류가 아니다.
- jsonl mtime은 단절 시각이 아니다 — 마지막 턴 +3분에 `away_summary`가 자동 기록된다.

## 3. 살아 있는 세션·채널
- `ListAgents` → offline/idle 확인. 이름으로만 메시지(ref는 기기마다 다르다).
- 파일 채널이 있으면(예: `<클라우드 드라이브>\<교환 폴더>\교환_*.txt`) mtime과 마지막 칸을 읽는다.
- 이어받았으면 **한 줄** 통보: 「리더는 새 세션 「<이름>」이 이어받았습니다. 채널 그대로.」 질문 0개.

## 4. 단절 원인 (에이전트에 위임 가능)
PowerShell(관리자 불필요):
```powershell
Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date '2026-09-23 12:30'); EndTime=(Get-Date '2026-09-23 13:35')} |
  Where-Object { $_.Id -in 1074,6005,6006,6008,7001,7002,41,42,107,109,12,13,10000,10001 } |
  Select-Object TimeCreated, Id, ProviderName, Message | Format-Table -Wrap
```
| ID | 뜻 |
|---|---|
| 1074 | 재시작 개시(주체 프로세스·사유 코드) — `MoUsoCoreWorker`/`TrustedInstaller` = Windows Update |
| 7002 / 7001 | 로그오프 / 로그온 |
| 109·13·12 | 커널 종료 / 부팅 |
| 42·107 / 1(Power-Troubleshooter) | 절전 / 복귀 |
| 10000·10001 / 4042 | 네트워크 프로필 연결·해제 |
활성 시간 = `HKLM\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings` ActiveHoursStart/End. 재부팅 대기 = `…\WindowsUpdate\Auto Update\RebootRequired` 키 유무. 업데이트 이력 = `(New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher().QueryHistory(0,20)`.

## 5. 보고 양식
| 세션 | 마지막에 하던 일 | 남긴 것 / 미완 |
|---|---|---|
+ 「이 세션에서 한 것」 표 + 원인 표(시각·근거·내용) + 열린 건 목록. 관측 시점을 병기.

## 6. 함정
- 에이전트에 시킨 셸 첫 줄이 입력 없는 `cat > file`이면 영원히 대기한다. 출력 0바이트가 오래 가면 `TaskStop`.
- 캘린더 커넥터 종일 이벤트는 하루 앞으로 밀린다 → 시간 지정 이벤트로.
- 업데이트 일시 중지·활성 시간 변경은 UAC 필요 → 원격에서 불가, 보고만.
