# Real client delivery probe (opt-in)

The bundled self-check emulates event formats; it does not prove a model received or followed a rule. This separate probe creates a temporary project, a single synthetic rule with a random verification token, and only the UserPromptSubmit hook. It never uses real project memory. A negative request must answer NONE with no new hook hit; a matching positive request must answer the exact token and record one new hit. Both must complete without model tool use.

Offline (no model calls, no account needed):

```console
python -B tools/live_client_probe.py
```

Claude Code (two actual subscription model requests, explicit opt-in):

```console
python -B tools/live_client_probe.py --client claude --live --model haiku
```

Claude settings are restricted to the fixture project; external MCP configurations are excluded, model tools are disabled, and session persistence is off. This uses the installed client's already authenticated account; no credentials are copied. It is a small synthetic canary, not a task-success benchmark, proof of general adherence, or guarantee that all client hooks work.

Codex: folder trust and individual hook trust are distinct. The experimental live path requires a separately authenticated, dedicated CODEX_HOME, a named available model, and one stable disposable project directory. Do not use your regular Codex profile. Prepare the directory offline (must not already exist):

```console
python -B tools/live_client_probe.py --prepare-codex ../phk-codex-fixture
```

In the dedicated authenticated profile, open Codex interactively **at that exact fixture path**. Accept folder trust if appropriate, then use the normal `/hooks` review to inspect and trust the fixture's UserPromptSubmit command. Exit without a model request. See the [official hook review guide](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks). A different temporary directory cannot reuse this hook review. Return to the original shell (without the dedicated CODEX_HOME set in that shell). Pass the exact same directory and profile explicitly:

```console
python -B tools/live_client_probe.py --client codex --live --codex-home <dedicated-test-profile> --codex-fixture ../phk-codex-fixture --reviewed-hook --model <available-model>
```

The flag acknowledges your review; it does not alter native trust state. The probe compares the fixture and hook files to the shipped versions, refreshes only the synthetic marker, uses read-only mode, turns off shell and subagent tools, and uses ephemeral sessions. It refuses changed or unexpected fixture files. No credentials are copied, no trust checks are bypassed, and no model calls take place at preparation. Remove the disposable fixture yourself once done if desired.

## Observations (2026-12-24–25)

| Client | Version | Actual completion | Negative | Positive |
|---|---|---|---|---|
| Claude Code (haiku alias) | 2.1.358 | Yes | NONE, 0 hits | exact random token, 1 hit |
| Codex (gpt-6.2-astra) | 0.179.0 | Yes | NONE, 0 hits | exact random token, 1 hit |
| Gemini CLI | not installed in test environment | not tested | — | — |
| Grok Build | not installed in test environment | not tested | — | — |

Windows, Python 3.13.15. Claude Code: two independent fresh probe runs verified the positive/negative controls. On December 25, Codex passed one complete paired probe in a separately authenticated profile after native folder trust and individual UserPromptSubmit review. Both turns completed with exact answers, exit code 0, and no model tool use. The earlier untrusted-hook baseline returned NONE for the positive request; it was not a trusted-hook test. No live calls run in CI; CI runs only the offline hook control. The probe reports pass/fail, hit deltas and client version, not the generated token or raw client logs.

For a separate exploratory comparison of task correctness and model usage, see the [paired task-outcome pilot](../task_outcome_pilot/README.en.md).
