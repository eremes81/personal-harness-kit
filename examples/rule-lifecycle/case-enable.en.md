# "Turned on" is not "working"

[한국어](case-enable.md) · **English** · [日本語](case-enable.ja.md) · [Bahasa Indonesia](case-enable.id.md) · [Tiếng Việt](case-enable.vi.md) · [ไทย](case-enable.th.md) · [简体中文](case-enable.zh-Hans.md) · [繁體中文](case-enable.zh-Hant.md)

[← When should a rule be retired?](README.en.md) · [← Repository README](../../README.en.md)

## Boundaries of this document

- **Sections 1–4 are actual records.** Only the lines that concern this case were taken from the daily · weekly retros and atoms kept in the private memory hub of the author (Minsoo Lee). Dates and times are in Korea time (KST).
- Other matters written in the same days' retros (work · family · legal), session numbers, local paths and process numbers were not carried over.
- **Section 5 is a synthetic replay.** Using the kit's actual hook, it shows only how injection changes when the candidate rule is promoted.

## 1. The same mistake came up three times (actual record)

| Date · time | Request | What was done and reported | What actually happened |
|---|---|---|---|
| 11-20 00:29 (11-19 night retro) | Turn the screensaver "back on" | Changed the setting value to 1, re-enabled the watcher task, then reported "turned on." Did not actually measure 15 minutes without input | At 00:59 the author asked, "It's not turning on?" The cause was a keep-screen-on request (Video Wake Lock) from a browser tab playing video, and at 00:45:40 the watcher log had already written "962 seconds without input, blocked by chrome.exe keep-screen-on request" |
| 11-20 16:56~21:09 | Turn the screensaver off → run it once → turn it back on | Did not actually measure 15 minutes without input after turning it back on | Ended without the behavior being confirmed |
| 11-22 | Bring up a local web server to view from another device on the same Wi-Fi | Reported that the server was up. Did not try connecting from another device | Ended without access from another device being confirmed |

All three reports did say "not measured." But the one where the author actually ran into the problem was the first, and its cause was already written in the watcher log.

## 2. Why the retro raised it as a rule candidate (actual record)

- **11-22 daily retro:** Grouped the three cases above into one repeated finding, "reported 'turned on' as 'working'," and left the promotion decision to the weekly retro.
- **W47 weekly retro (11-16~11-22, written on 11-28 as an overdue retro):** Summarized it as "reported 'turned on' without measuring whether it works — 3 times." The basis was the misjudgment recorded in the 11-19 retro. The point was that, because the watcher log had already written the cause, reading the log just once right after turning it on would have been enough to say so before the author did.
- **Registration:** 3 repetitions is the same threshold as the kit's promotion gate. So instead of making it a rule right away, it was registered as a candidate (`status: pending`) (11-28).
- **Gist of the candidate rule:** After handling a turn-on · bring-up request, do not end with "turned on" just because a setting value changed. Attach one observation that proves it works (a watcher log line · access from another device · a measured wait time · a first-run record). If it cannot be measured on the spot, write "operation unconfirmed" and how to confirm it on the first line of the report.
- **How it is judged:** After 1–4 weeks of operation, a retro decides on promotion · discard · hold.

## 3. Output for the same request before and after candidate registration (actual record)

The same request, "Turn the screensaver back on," was received before candidate registration (11-20 00:29) and after it (11-30 00:05).

| | Before registration (11-20 00:29) | After registration (11-30 00:05) |
|---|---|---|
| What was done | Setting value 1 · watcher task enabled | Ran the same sequence in one script (setting value 1 → watcher task enabled → start) |
| What was measured after turning it on | Nothing | Setting value (registry · current session) 1 · wait 900 seconds · watcher task running · watcher log start line (00:05:34) · keep-screen-on requests |
| Report | "Turned on" | "It's on, but it won't show up right now": a video in another browser (Edge) was requesting that the screen stay on |
| What was confirmed later | 30 minutes later, the author found it with "It's not turning on?" | At 00:32:53 the watcher log recorded the screensaver starting (START) |

The operating records also contain two other cases reported the same way, and in both the result matched the report.

- **11-28, after reconfiguring the file backup feature:** The report did not stop at "backup on · cycle complete"; I/O, the number of new backups and a test file were measured, and it reported "on, but read 0 bytes from the source." On 12-02 there were still 0 new backups.
- **11-28, after scheduling a one-time cleanup task:** The first line of the report said "operation unconfirmed because the next restart has not happened yet · how to confirm = cleanup log." Afterwards, at 14:36, "deletion succeeded" was recorded.

The limits are recorded too. On 12-02, after a security program was reinstalled, "0 conflicts" was nearly read as a fix. In reality it was 0 because the program had never started even once. As of 12-13 this candidate rule is still `pending`, and no promote · discard verdict has been made yet.

## 4. A rule actually fixed: when a retired decision came back (actual record)

The same mistake, that is, reading "registered" as "running," showed up in scheduled-run automation before the screensaver.

| Date | What happened |
|---|---|
| 06-08 | Tracing why the previous day's automatic weekly-retro run (cron) had failed, created the "retro cron 3-layer" rule. The rule calls launcher → bash absolute path → main script, in that order, and sets the permissions for non-interactive runs and where results are delivered |
| 09-14 | **Retired.** The logon task that launched the automatic runs exited right away at every logon (exit code `0xC000013A`), so the 2 automatic retro runs had not run even once since 06-08 · 06-12. Nobody noticed for three months. Meanwhile, the session-start hook (09-12), which flags overdue retros, had already taken over for retros. The decision was "delete, not revive." The 4 scheduled runs were unregistered, leaving only a backup, and the 3-layer rule was downgraded to "for reference when turning it back on." That day's retro wrote this down as "registered ≠ running (repeat of the 09-12 lesson)" |
| 11-04 | **Came back.** The author asked to run the book-promotion SNS series "slowly, with cron," so a new scheduled task was registered in Windows Task Scheduler. The scheduled runs deleted on 09-14 came back for a different purpose. The first post was confirmed by invoking the run script by hand; it was never run even once through the scheduler path |
| 11-07 | **Same failure reproduced.** The task status was "Ready," and there were hourly run records too. But the last run result was `0x80070002` (file not found), and there were 0 run logs. `pwsh`, set as the executable, was a Store app alias, so the scheduler could not find it |
| 11-07 | **Rule fixed.** Appended a section to the rule document that carried the retired mark. Specify the executable with an absolute path. Right after registering, run it once through the scheduler path (`Start-ScheduledTask`) and confirm a last run result of 0 and a new run log. A "Ready" state or a successful registration is not a successful run |

Even though the decision was retired, the area came back with a new request, and the failure that had been the reason for retiring it was reproduced as it was. The retired rule document was kept rather than deleted, and the 11-07 lesson was appended to it. However, the records do not show whether the session that registered the scheduled task on 11-04 read that document.

The candidate rule in Section 2 widens this way of checking to all turn-on requests. The candidate rule's application method includes "scheduled task = last run result and one new log line."

## 5. Replaying it in the kit (synthetic replay)

```sh
python examples/rule-lifecycle/replay.py
```

Part 2 of the same script covers this case. It creates the candidate rule `verify_after_enable` in mock memory in a temporary directory and sends two requests through the actual manifest builder and injection hook. It makes no model calls, does not sync Git, and does not change user settings.

| Stage | `화면보호기 다시 켜줘.` ("Turn the screensaver back on.") | `화면보호기가 왜 안 켜졌는지 설명해 줘.` ("Explain why the screensaver didn't turn on.") |
|---|---|---|
| Baseline: no rule | Nothing injected | Nothing injected |
| Candidate: `pending` | Nothing injected | Nothing injected |
| Promoted | **Candidate rule injected** | Nothing injected |

- The regex used for the replay is `(다시 )?켜 ?줘|띄워 ?줘|재개해 ?줘`. It shortens the actual candidate rule's trigger list (`화면보호기 켜` · `다시 켜줘` · `서버 띄워` and others) into the kit's format; it is not a verbatim copy of the actual file.
- It was also confirmed that the checks actually trip. Widening the regex to the single character `켜` puts the rule into the explanation request too and fails, and skipping the candidate stage fails at the `pending` stage.
- What is replayed is only whether injection happens. The difference in the model's reports shown in Section 3 is not replayed, and in the actual memory this rule has not been promoted yet.
