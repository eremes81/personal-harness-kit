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

Codex: the experimental live path requires a separately authenticated, dedicated CODEX_HOME and an available model that you explicitly name. Do not use a regular Codex profile. The test trusts the temporary project only within that dedicated profile, uses read-only mode, turns off shell and subagent tools, and uses ephemeral sessions. It does not bypass hook trust or copy credentials.

```console
python -B tools/live_client_probe.py --client codex --live --codex-home <dedicated-test-profile> --model <available-model>
```

## Observations (2026-12-24)

| Client | Version | Actual completion | Negative | Positive |
|---|---|---|---|---|
| Claude Code (haiku alias) | 2.1.358 | Yes | NONE, 0 hits | exact random token, 1 hit |
| Codex | 0.179.0 | Baseline only | not measured | untrusted project hook skipped; actual model returned NONE |
| Gemini CLI | not installed in test environment | not tested | — | — |
| Grok Build | not installed in test environment | not tested | — | — |

Windows, Python 3.13.15. Claude Code: two independent fresh probe runs verified the positive/negative controls. Codex live-hook validation is pending dedicated profile authentication; the baseline used the existing login with user config ignored and no saved project trust. No live calls run in CI; CI runs only the offline hook control. The probe reports pass/fail, hit deltas and client version, not the generated token or raw client logs.
