# Exploratory descriptor-only semantic selector (not a runtime feature)

[한국어](README.md) · [Frozen V3 retrieval results](../README.en.md)

After the scoped regex approach failed on the new-domain V3 corpus, a separate evaluator (Astra 6.2 ultra, fresh context without inherited conversation) was given only these two artifacts: [prompt-only rows](prompts-only.psv) and [six rule descriptors](rules-descriptions.txt). Root reports no labels, config, earlier scores or answer keys were supplied. Category and language columns were supplied, which may cue the type of task; the evaluator received all 72 prompts in one batch. Its returned ranked IDs were preserved before scoring at `ed5ee1b450b6ac9a3c40de69634e803d198ae34f`. No reranking or prompt retries were used. Gold remains frozen and AI-authored without human review.

| Ranked ID selection | Precision | Recall | Exact set | FP | FN |
|---|---:|---:|---:|---:|---:|
| Uncapped | 81/81 | 81/81 | 72/72 | 0 | 0 |
| First three | 75/75 | 75/81 | 66/72 | 0 | 6 |

The evaluator could see the `category` column. All 12 `multi` prompts required two rules each, and all six `over_cap` prompts required four each. For these 18 prompts the category alone indicated how many IDs to select.

All 21 no-rule cases stayed empty. With a three-rule cap, all six omissions arise from the six queries requiring four rules: B022, B024, B047, B048, B071, B072. The capped exact set reaches the structural limit for this corpus.

This is promising evidence for semantic routing in an offline batch, **not the behavior of the Personal Harness Kit hook**. It is not a deployed router, actual rule-body rendering, application or model context receipt, obedience, cost, token or latency experiment. No character counts are claimed for this method. A single highly structured synthetic batch, with category hints and rule descriptors aligned to the benchmark task definitions, is not a production estimate or world percentile. V3's low recall remains the tested runtime baseline.

Recompute without any model calls:

```console
python benchmarks/rule_retrieval_v3/exploratory_selector/score.py --json selector-results.json
```

See [ranked output](predictions.psv), [score](results.json), and PROTOCOL.sha256. The script verifies exact alignment of prompt-only material with the frozen cases, known six IDs, ordering, completeness and no duplicate predictions. It separately calculates uncapped and first-three metrics and deliberately checks an incorrect-output control.

## Original proposed next-stage architecture (see CLI replay below)

1. Present only compact rule descriptors and opaque stable IDs; avoid injecting every body into the initial prompt.
2. Ask the authorized model to submit a structured ranked list of candidate IDs. Validate schema, known IDs, uniqueness, role scope and a hard budget before any retrieval. Treat candidates as untrusted suggestions, not permission to act.
3. Use a read-only allowlisted fetcher to resolve the selected IDs inside the correct isolated memory scope; reject path escapes, unknown IDs, disabled scopes, and malformed input. Enforce context budget; surface truncation and cap omissions rather than silently reporting full delivery. Include a clear fallback for unavailable/uncertain selection.
4. Test on separately curated, human-checked unseen tasks **one request at a time without category hints**, measure actual end-to-end body delivery, latency, cost and compliance versus deterministic baseline at equal budget. Confirm app integration, fail-closed access boundary, and no unnecessary paid calls.

None of these proposed runtime features is included in the scored output.

## Optional catalog/fetch replay (implemented; separate from the selector score)

The optional CLI now implements the read-only catalog and ID fetch, but not model selection or hook integration. Run from the repository root:

```console
python -B benchmarks/rule_retrieval_v3/exploratory_selector/replay_catalog.py
```

On Windows/Python 3.13.15, replaying the frozen predictions through the actual CLI retrieved 75 exact synthetic rule bodies across 51 nonempty requests; 66/72 exact sets, 75/81 recall, no false positives. All six four-ID requests were rejected atomically before an explicit first-three retry. The catalog JSON was 1,191 characters and the 51 successful fetch JSON responses totaled 25,948 characters (including envelopes, excluding the final newline). These are replayed CLI responses, not agent context, token counts, or measured live selector cost. Empty selections make no fetch.
