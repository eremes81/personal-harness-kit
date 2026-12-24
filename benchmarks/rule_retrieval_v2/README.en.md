# Scoped retrieval v2 — controlled comparison

[한국어](README.md) · [Frozen v1 benchmark](../rule_retrieval_v1/README.en.md)

Run from the repository root (tested Linux, Python 3.12.16). Standard library only; the comparison retrieves the frozen original hook from local Git history, not the network.

```console
python benchmarks/rule_retrieval_v2/run.py --json comparison.json
python -m unittest discover -s benchmarks/rule_retrieval_v2 -p test_scoped.py
python tools/kit_selfcheck.py
```

For an archive without Git history, supply the original hook with `--baseline-hook FILE`. Its SHA-256 must be the value recorded in the runner. The two corpora, body text, scores, role, cap of 3, body cutoff 6,000 characters, and scorer are unchanged across methods.

| Corpus / method | Precision (TP/delivered) | Recall (TP/required) | Exact | FP | Context chars |
|---|---:|---:|---:|---:|---:|
| Development 100 — original | 76/100 | 76/95 | 57/100 | 24 | 17,502 |
| Development — expanded aliases only | 92/116 | 92/95 | 73/100 | 24 | 20,310 |
| Development — scoped | 91/91 | 91/95 | 96/100 | 0 | 15,943 |
| Holdout 72 — original | 45/75 | 45/62 | 26/72 | 30 | 13,129 |
| Holdout — expanded aliases only | 60/90 | 60/62 | 40/72 | 30 | 15,741 |
| Holdout — scoped | 60/60 | 60/62 | 70/72 | 0 | 10,484 |

The holdout scoped run had 2 fewer-than-required rule occurrences, both due to the unchanged three-match cap; the development run had 4 misses, of which 3 were due to the cap. Case 076 has Japanese inflection 訳し outside the explicitly configured intent patterns; the cap-free diagnostic still misses it. Negative prompts receiving any rule fell from 18/36 to 0/36 on development and from 18/26 to 0/26 on holdout. Character counts are emitted decoded text including wrappers, not tokens or cost. No latency/overhead measurements were made.

## What changed

- Config-only: [candidate.json](candidate.json) contains broader aliases. The alias-only arm isolates their effect.
- Generic hook feature: optionally use `jit.intent_regex` (required action) and/or `jit.exclude_regex` (reject scope). If present, at least one punctuation-delimited span must match the subject and optional intent, without matching the exclusion. The hook splits on explicit sentence punctuation, semicolons and newlines, not on grammar. If both fields are absent, the legacy matcher still uses the whole prompt. Rule priority, score roles, cap and truncation behavior are unchanged. No installed memory or default rule configuration is changed.
- The atom creation, manifest rebuild/check, frontmatter lint and manifest checker support both fields for personal and team memory. Example: `new_atom.py feedback garden "Prune rule" --regex "orchid" --intent-regex "prune" --exclude-regex "do not"`. See [SCHEMA.md](../../SCHEMA.md). Invalid optional patterns disable only that atom at runtime and fail lints.
- The new engine with original fields is compared against the original hook on all 172 prompts, including emitted context SHA-256 and hit IDs. The runner aborts on mismatch. It also checks a positive control, unrelated request, and logged-but-truncated body for every arm. Cap-free diagnostics are not scored and are only reported for original and scoped arms.
- A separate five-test module exercises legacy/scoped behavior, mixed-language punctuation, invalid config, truncated body, and personal+team tool round trip; the existing three scorer tests and 48 kit checks also pass locally. CI now requests the scorer and scoped tests, but no new CI run has been observed.

## Limits and freeze record

The original 100 queries/rules were preserved. The additional 72 explicit labels in [holdout.psv](holdout.psv) were committed at `382ad7210c5ce4f7132c9772d2365cbef1f7a682` before changing the matcher, then baseline-measured. SHA-256: `5e3b46c6db205f235e6585581ea9607431eb175b502df38a688a13c87c42cf71`. Original baseline hook commit: `5f54433fd40cec2b632e1840eb8aa84f7beb98c2`. The same AI authored both datasets and the candidate matcher, and knew the holdout wording; this is a **frozen separate corpus, not an independent, human-annotated or blind evaluation**. The holdout was not updated after baseline and the candidate patterns were not retuned after the first scored comparison. The prompts include deliberately keyword-separable tasks. Results cannot establish world ranking, production accuracy, or that real agents follow the retrieved rules.

This approach can reject a valid positive instruction when an unrelated negation shares its span; cross-clause subject and intent can also cause false positives. It does not resolve negation, grammatical scope, pronouns, or time-of-day semantics. Regex aliases must be curated. The diagnostic deliberately exposes count-cap omissions rather than raising the cap to inflate scores. Next independent tests should be curated by other users on unfamiliar rules and real workflows, followed by app delivery and compliance experiments at the same context budget.
