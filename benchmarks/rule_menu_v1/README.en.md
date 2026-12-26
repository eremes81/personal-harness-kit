# Rule menu — letting the model choose rules by description

[한국어](README.md) · [The v3 failure to generalize that prompted this](../rule_retrieval_v3/README.en.md)

For rules the regex did not select, the hook can also send "name — description → path" (`rule_menu_chars`, off by default), and the model in the conversation opens the files that apply with Read. Each prompt ran in a new Claude Code session, counting the real hook and real file reads.

## Results (2026-12-27, Windows, Claude Code 2.1.358, 60 prompts, 51 required rules)

| Method | Delivered (correct/required) | Wrongly delivered | Of those, wrongly chosen by the model | Exact set |
|---|---:|---:|---:|---:|
| Regex only | 20/51 | 9 | — | 24/60 |
| Menu, Sonnet 5.6, run 1 | 51/51 | 9 | 0 | 51/60 |
| Menu, Sonnet 5.6, run 2 | 51/51 | 9 | 0 | 51/60 |
| Menu, Sonnet 5.6, after two unrelated prompts | 51/51 | 9 | 0 | 51/60 |
| Menu, Haiku 5.5 | 51/51 | 23 | 14 | 43/60 |

- Recall rose from 39.2% to 100%. **All 9 wrong deliveries came from the regex**, so the menu does not reduce them (a late fee in a short story, the discard pile in a card game).
- "After two unrelated prompts" uses `reinject_every: 20`, so the menu was sent once, on the first prompt. The run checks that it was not sent again.
- Haiku missed nothing but read 14 rules it did not need, and 3 of 60 prompts (L005, L009, L033) hit the six-turn limit before it finished answering. The table includes what it read on those three; the `menu` summary in the result file excludes them.
- With eight rules the menu adds about 1,000 to 1,350 characters per prompt, or once per interval with `reinject_every`. The time and tokens for the extra file reads were not measured.

## What was done to keep it fair

1. Rules, regexes, descriptions and the runner were committed before any prompt existed.
2. A separate agent that saw only short rule specifications wrote the prompts. They were committed as received, then scored for the first time. Rules, descriptions, prompts and the hook were not changed after scoring. The runner only gained the "ask later" condition after run 1.
3. The model received one prompt at a time, without its category or answer. User settings were not loaded.
4. Another agent, without the answers, labelled all 60 prompts again and agreed on every one ([labels-second-reader.psv](labels-second-reader.psv)).

## Limits

- The prompt writer, the second labeller and the choosing model are all Claude. They may share blind spots. **This is not an independent, human-reviewed evaluation.**
- The specifications given to the prompt writer mean nearly the same as the menu descriptions. Expect lower scores when descriptions are poor or rules resemble each other.
- There are only eight rules. Dozens or hundreds were not tested, and rules with lower scores are dropped when the menu does not fit in 2,000 characters.
- The regexes were written on this project's side without seeing the prompts. More careful regexes could narrow the gap.
- Only reading was counted, not whether the answer followed the rule. Codex, Gemini CLI and Grok Build were not tested. The menu does nothing where file reading is blocked.

## Reproduce

```console
python benchmarks/rule_menu_v1/run.py
python benchmarks/rule_menu_v1/run.py --live --model sonnet --json result.json
python benchmarks/rule_menu_v1/run.py --live --later --model sonnet
```

The first line scores the regex only and calls no model. `--live` opens one session per prompt with your signed-in Claude Code and uses your quota. Per-prompt results are in `results-*.json`; input hashes are in [FROZEN.sha256](FROZEN.sha256).
