# Paired synthetic task-outcome pilot

This is a small, reproducible **exploratory** comparison of three arms on identical task prompts: no rules, all eight rules, and JIT-selected rules. Each arm uses the same shipped injector, model, low reasoning setting and isolated, ephemeral Codex session; shell and subagents are disabled. Only the synthetic manifest changes. All-rule mode deliberately removes the three-atom cap for this comparison. Use the same native-reviewed fixture as [the live-client probe](../live_client/README.en.md).

## Reproduce

```console
python -B benchmarks/task_outcome_pilot/run.py
```

Offline checks the actual injector: exact selected rule IDs and injected character counts. Live is opt-in and runs **12 actual subscription model requests** (four tasks, three arms). First follow the fixture setup and native hook review in the live-client guide.

```console
python -B benchmarks/task_outcome_pilot/run.py --live --codex-home <dedicated-test-profile> --codex-fixture <reviewed-fixture> --reviewed-hook --model <available-model>
```

The prompts, synthetic rules, expected JSON answers and scoring are in run.py. Exact JSON equality is scored; a transport failure, incomplete turn, tool call, or mismatched hook log invalidates a control and stops the run. Arm order rotates by task. The direct injector checks are local, and the model cannot inspect the rules by tools. Only synthetic prompts and named rule IDs are logged in the disposable fixture.

## One observed run: 2026-12-25 (Windows, Codex 0.179.0, GPT-6.2 Astra, low)

| Arm | Exact answers | Injected characters | Reported input tokens | Cached input tokens | Output tokens | Client wall seconds |
|---|---:|---:|---:|---:|---:|---:|
| None | 3/4 | 0 | 49,029 | 41,088 | 90 | 17.160 |
| All eight | 4/4 | 9,024 | 51,081 | 44,288 | 44 | 16.567 |
| JIT | 4/4 | 1,237 | 49,334 | 44,416 | 44 | 16.788 |

12/12 controls completed, no model tool use; all observed rule IDs agreed with their respective arm. The project-specific reward ledger was wrong without rules, correct in both rule arms. With JIT, the neutral arithmetic task received zero rules. The JIT arm matched all-rule accuracy on these four cases, with 86.29% fewer injected characters and 3.42% fewer total reported input tokens than the all-rule arm. The system/client overhead is included in input tokens; cache mix and timing differ, and this is not measured financial savings. See [per-case record](results-2026-12-25.json).

Limitations: four synthetic, author-designed tasks with explicit matching keywords, one run per condition, one model/client; no independent human labeling, no inference about real-project productivity or worldwide rank. The no-rules model independently got two rule-based cases right, so the positive result is not universal. Separate fresh sessions prevent normal conversation carryover but do not control provider caching, sampling, or backend variability. This is not the semantic retrieval benchmark, and does not establish that JIT improves all-rule accuracy. Extend with preregistered cases from independent authors and repeated runs before making general claims.
