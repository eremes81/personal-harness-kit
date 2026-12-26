# Phase 3 — unseen-domain transfer: retrieval did not generalize

[한국어](README.md) · [Previous controlled comparison](../rule_retrieval_v2/README.en.md)

[Exploratory descriptor-only ranked ID result](exploratory_selector/README.en.md). This evaluates offline selection, not the actual hook.

The v2 scoped matcher looked excellent on AI-authored prompts whose wording was familiar to the matcher author. This phase separates the authors: a different AI agent received only the six new [rule specifications](specs.md), not the regex, candidate config or previous prompts. The config author committed its six bodies, baseline and candidate settings at `98823e8ca8a2497d0fb61dba2d45b4625bdd6f16`, then the runner at `a4449c6ea41203813458acadae81deaf395a35d7`, before receiving the other author's cases. The 72 case rows were then preserved verbatim (header whitespace normalized, caveat not a row), committed at `b5ba2d2442ce4e667e66e20ea37867495bb13dea` and scored once on the frozen setup. No rules, patterns or cases were retuned. This is author-separated and prompt-hidden until the configuration freeze, but still synthetic **AI-authored labels without independent human adjudication**.

## Observed result

| Method | Precision (TP/delivered) | Recall (TP/required) | Exact set | FP | FN | Context chars |
|---|---:|---:|---:|---:|---:|---:|
| None | undefined | 0/81 | 21/72 | 0 | 81 | 0 |
| Load all uncapped | 81/432 | 81/81 | 0/72 | 351 | 0 | 109,368 |
| Baseline keywords | 22/36 | 22/81 | 17/72 | 14 | 59 | 8,942 |
| Expanded aliases | 33/52 | 33/81 | 20/72 | 19 | 48 | 13,207 |
| Scoped aliases + intent/exclude | 17/22 | 17/81 | 22/72 | 5 | 64 | 5,431 |

Scoped precision increased (61.11% → 77.27%), but recall fell (27.16% → 20.99%). The exact-set score is only one query above the none baseline. Fewer false positives and less context do **not** compensate for these missing rules. The 21 no-rule prompts with any false positive fell from 12 to 3. Gold contains 81 relevant rule occurrences; six prompts require four rules, so at most 66/72 exact sets are possible with max_matches=3 even for a perfect matcher. In practice, the cap-free diagnostic showed **zero gold omissions caused by the count cap** in all three JIT arms: the matcher was missing rules before ranking.

### Language and category outcomes (complete exact-set matches)

| Group | n | Baseline | Expanded aliases | Scoped |
|---|---:|---:|---:|---:|
| English | 24 | 7 | 7 | 7 |
| Korean | 24 | 5 | 7 | 7 |
| Japanese | 24 | 5 | 6 | 8 |
| Direct | 10 | 5 | 8 | 3 |
| Paraphrase | 15 | 2 | 3 | 0 |
| Same word | 10 | 4 | 4 | 8 |
| Multi-rule | 12 | 0 | 1 | 1 |
| Negation | 8 | 3 | 2 | 5 |
| Distractor | 6 | 0 | 0 | 0 |
| Over cap | 6 | 0 | 0 | 0 |
| Irrelevant | 3 | 2 | 1 | 3 |
| Ambiguous | 2 | 1 | 1 | 2 |

The 64 scoped false negatives were diagnosed from the frozen regex and recorded outcomes: 48 lacked a subject-pattern match anywhere, 12 had a subject match but no intent-pattern match, and 4 matched both on the whole prompt but not in a single punctuation span. No miss was attributable solely to exclusion or count cap; the counts are mutually exclusive under that diagnostic order. For example, B004's package subject and later upgrade instruction are in different scopes, B049 mentions an invoice in one sentence and requests checking in another, and all 15 expected localization rules went undelivered when users requested localized text without a recognized topic phrase. B010 and B034 show fictional incident-report mentions triggering despite the requested creative task. B018's retrospective upgrade mention falsely triggers the dependency rule. The matcher lacks semantic task recognition, scope resolution and hypothetical/narrative understanding; this evaluation does not justify broadening defaults or claiming superiority.

## Reproduce

```console
python benchmarks/rule_retrieval_v3/run.py --cases benchmarks/rule_retrieval_v3/cases.psv --cases-sha256 247869ebd53d674368f340c93ccb218a0ca3069cc74b21d4bea7a6f470f760e5 --json comparison.json
python -m unittest discover -s benchmarks/rule_retrieval_v1 -p test_metrics.py
python -m unittest discover -s benchmarks/rule_retrieval_v2 -p test_scoped.py
python tools/kit_selfcheck.py
```

The first-run output is [results.json](results.json); it records per-prompt body delivery, character counts, log IDs, language/category breakdowns and extra cap-free diagnostic, not model output. The scorer detects an explicitly truncated full-delivery control (all six hit logs but no complete rule bodies) and uses unchanged V2 engine. The 3-hit / 6,000-character-per-body cap, role, six bodies and priorities are identical in all JIT arms. None and all-uncapped are reference controls, not equal-budget peers. FROZEN.sha256 records configs and runner; CASES.sha256 freezes corpus; RESULTS.sha256 identifies the result without retuning. Measured Linux Python 3.12.16, no paid calls, no actual client compliance, no latency measurements.

## Quality gates before a stronger release claim

Do not infer a global percentile. Need another unseen domain with independently human-checked labels, meaningful recall and precision thresholds at the same cap (e.g. ≥90% each as a proposed project gate, not an industry ranking), by-language results and negative/low-confidence handling. A future design may use intent hints, explicit user-selected rule tags, semantic retrieval or calibrated uncertainty, but requires a new frozen independent evaluation. Do not improve the reported V3 number by tuning on this corpus.

A separate Windows root check of v2 (not this runner, and not full integration): Python 3.13.15 scoped tests 5/5 plus kit checks 48/48. Installed Claude Code 2.1.358 launched two isolated unsigned-in print sessions: both emitted UserPromptSubmit hook_response, the positive contained a synthetic canary and changed the synthetic log, the negative did neither. Both then exited 1 at authentication: no model receipt or compliance evidence. Installed Codex 0.179.0 failed isolated authentication before a hook event; Gemini/Grok were not installed. No real memory or credential stores were copied. Raw client logs are not part of this repository.

Still needed: supported clients with authorized isolated accounts and actual context receipt plus rule compliance tests, new-user install/doctor/upgrade/remove against temporary projects, interrupted backup/restore and race/concurrency regression, supported OS/Python CI. Keep feature opt-in while retrieval recall is this low.
