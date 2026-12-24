# When should a rule be retired?

[한국어](README.md) · **English** · [日本語](README.ja.md) · [Bahasa Indonesia](README.id.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

[← Repository README](../../README.en.md)

**Another real case:** ["Turned on" is not "working"](case-enable.en.md): a mistake repeated three times, taken from private retros · the same request before and after the candidate rule · a retired decision that came back and the rule fixed as a result

## What the published record shows, and what the replay adds

In §3.1.4 of [*AI Workflow for Game Designers*](https://github.com/eremes81/game-design-ai-practice-en), Minsoo Lee and Jihee Jo describe a check of the `effect_id` field in skill data. The first report, based on the exported data, flagged one passive-skill row with `effect_id: 0` for review. The designer clarified that zero was a valid value meaning “no effect” in this project. With that rule and the same input, check (C), for empty or zero values, went **from one reported violation to none**. This is the published before-and-after result for one row. It does not establish a reduction in other checks or subsequent work.

The exercise below is **a new synthetic replay** based on that published record. It does not reproduce company data or actual retrospectives, and it is not a record of the rules below being promoted or retired in practice.

## Compare before and after using the same two requests

```sh
python examples/rule-lifecycle/replay.py
```

Run from the repository root. Only the Python standard library is needed. The replay runs the actual manifest builder and injection hook against mock memory in a temporary directory. It makes no model calls, does not sync Git, and does not change user settings.

| Stage | Export QA request | Glossary translation request |
|---|---|---|
| Baseline: no rule | Nothing injected | Nothing injected |
| Candidate: `pending` | Nothing injected | Nothing injected |
| Promoted: any match for `effect_id` | Old rule injected | **Old rule injected unnecessarily** |
| After retirement: starts with `[EXPORT-QA]` and has `effect_id` on the same line | Replacement rule injected | Nothing injected |

**Why retire it?** The same field name does not make two requests the same task. The old rule helped with data validation but also inserted QA instructions into glossary translation. The replacement applies only to explicitly marked QA requests. It tells the agent to use the current export and schema and distinguish `null` from deliberate zero. `[EXPORT-QA]` is an explicit marker in this example, not automatic intent classification by the kit.

**How to retire it:** Remove the old rule from active memory and keep the original and the reason for retirement somewhere the hook does not read. If `MEMORY.md` still points to it, remove that entry from the active index. Before rebuilding the manifest, `build_manifest.py --check` detects the mismatch. After rebuilding, run the same two requests and check that only the replacement appears, and only on the intended request. If the replacement is wrong too, do not immediately revert to the broad rule. Record the conflicting input and expected result in the retrospective, then move the replacement back to candidate status.

**What was verified:** Eight injection checks and stale-manifest detection. The replay verifies that unnecessary injection disappears on these inputs, not how often the model follows the rules or how much real-world error rates fall. To decide whether to adopt the rule, compare outputs on the same data.
