<div align="center">

# 🧭 Personal Harness Kit

**A harness that loads the right rules for your AI coding agent at the right time**

The public edition of the harness a game designer with 24 years in the industry actually uses, with only personal and company data removed.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-D97757)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-ready-412991)
![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-ready-4285F4)
![Grok Build](https://img.shields.io/badge/Grok_Build-ready-000000)

**🌐 Languages:** [한국어 — Original](README.md) · **English** · [日本語](README.ja.md) · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [Tiếng Việt](README.vi.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

</div>

> [!TIP]
> 💛 **If this kit helped you, please support it by buying the book** — [*AI Workflow for Game Designers*](https://www.amazon.com/dp/B0H421TWBM) (Amazon Kindle, English edition)
>
> 📖 **The book this kit comes from** — [AI Workflow for Game Designers](https://github.com/eremes81/game-design-ai-practice-en) (full text free on GitHub · 7 language editions)
> 🧰 **If you are new**, you can also start with [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.en.md), the smallest skeleton.
>
> 🥚 **The author's YouTube channel** — [AI-K-Eggman](https://www.youtube.com/@AI-K-Eggman) (a way of taking a comedic approach)

**When should a rule be retired?** [Replay a worked example](examples/rule-lifecycle/README.en.md) with the actual hook: an export QA rule also fires on a glossary translation, then stays out of that request after replacement.

**How well does it retrieve rules?** [Compare the actual hook on 100 fixed prompts](benchmarks/rule_retrieval_v1/README.en.md), with no-context and load-all baselines, precision, recall and failure cases.

[Scoped retrieval comparison on 100 + 72 frozen prompts](benchmarks/rule_retrieval_v2/README.en.md) (opt-in matcher, synthetic evaluation, not independent or blind).

[Author-separated unseen-domain test: failure to generalize](benchmarks/rule_retrieval_v3/README.en.md). High scores on the earlier synthetic data did not transfer.

[Rule menu: letting the model choose by description](benchmarks/rule_menu_v1/README.en.md). On 60 prompts from a new domain, recall rose from 39% to 100% (opt-in; Claude Code, AI-written prompts, eight rules). A smaller model also read rules it did not need. To turn it on, add `"rule_menu_chars": 2000` to `config` in `memory/_jit_manifest.json`.

---

## 🚀 5-minute quickstart: verify your first rule

This path assumes Claude Code is already installed. Use a fresh clone without global kit hooks or personal memory.

```bash
git clone https://github.com/eremes81/personal-harness-kit.git
cd personal-harness-kit
python tools/kit_selfcheck.py
```

Run `claude` in the same folder and send each prompt in a fresh session.

| Prompt | Expected |
|---|---|
| `사이드 프로젝트 일정 공유 도구 어디까지 했지?` | Includes `project_sample` |
| `오늘은 테스트만 합니다.` | No `project_sample` (`collab_rules` may still appear) |

Check `additionalContext` in the [hook result](https://code.claude.com/docs/en/hooks#debug-hooks), not the model’s reply. Passing the self-check is not proof of live injection.

## ✨ At a glance

| | Feature | In one line |
|:-:|---|---|
| 🧠 | **Inject only the memories you need, when you need them** | Every time you talk to the agent, it finds the rules · decisions · feedback (atoms) that fit the conversation and hands them to the AI first |
| 🔁 | **A loop where retros become rules** | A finding observed at least three times qualifies for candidate review. Promote it to a formal rule only after confirming that it helps in real work |
| 📌 | **Don't lose the thread when the conversation is compacted** | Just before a long conversation is compacted, it saves a record, and after compaction it re-injects what to pick up next |
| 🔒 | **Memory lives in a private repository** | Automatically pushes the memory folder to a private git repository at every session start and end |
| 🧭 | **One role line per session** | Even with several sessions open at once, it settles who writes the shared files so they don't overwrite each other |
| 📚 | **Stack documents in a hierarchy** | Splits planning · design documents into layers from principles (L0) down to implementation details (L3), and the checker catches it when the hierarchy is inverted or a confirmed document rests on a draft |
| 📋 | **Open-items ledger** | Keeps each unfinished item as one file, and shows the count per person in one line every time you open a session. Nothing closes without evidence |
| 👥 | **Memory the team shares (optional)** | Injects team rules (`team_memory/`) together with personal ones, and at session start identifies whose session it is and loads that person's working style. If it can't tell, it has the AI ask |
| 🛡️ | **Block only irreversible actions** | Before a revert that would erase uncommitted edits, shows the files that would be lost and asks for confirmation |
| 🧪 | **A kit that checks itself** | Runs the hooks with the four tools' actual input formats, and checks that deliberately broken input is caught too |

---

## 🤔 Why it was made

No matter how many rules you write for an AI, **a rule that is never read is a rule that doesn't exist.**

Measured by the author: once the rules file passed 50,000 characters, it was cut off at the injection limit (6,000 characters), and **the last 89% never reached the AI even once.** So instead of writing more rules, the author switched to injecting only the rules needed, at the moment they are needed. Retros then check again where each rule came from and whether it still holds. This kit bundles those two things: **"inject on time" and "fix through retros."**

---

## 🗺️ How a day runs

```mermaid
flowchart LR
    A([🌅 Session start]) --> B[One role line<br/>role_line]
    A --> C[Overdue-retro reminder<br/>retro_check]
    A --> D[Memory repo sync<br/>hub_git_sync]
    A --> L[Open items in one line<br/>open_items_line]
    A --> T[Team member · working style<br/>team_line]
    B & C & D & L & T --> E{{💬 Every time you talk to it}}
    E --> F[Inject matching atoms<br/>inject_memory]
    F --> G[Work]
    G -->|revert| S[Revert confirmation<br/>revert_guard]
    S --> G
    G -->|When the conversation gets long| H[Record before compaction · handoff after<br/>compact_handoff]
    H --> G
    G -->|“end session”| I[session-end<br/>5-step wrap-up]
    I --> J[retro<br/>daily retro · promotion candidates]
    J --> K([🌙 Session end → push to repo])
```

---

## 📦 Components

### 🪝 Hooks — mechanisms that run automatically at set moments (`.claude/hooks/`)

| Hook | When | What it does | Tools |
|---|---|---|---|
| `inject_memory.py` | Every prompt | Finds the atoms (personal · team) that fit the conversation and injects them first | All four tools |
| `retro_check.py` | Session start | Alerts you if the last retro is more than 7 days overdue | All four tools |
| `role_line.py` | Session start | One line stating this session's role | All four tools |
| `hub_git_sync.py` | Session start · end | Commits · pushes the memory folder to a private repo | Start = all four tools · end = Claude Code |
| `compact_handoff.py` | Before · after compaction, after responses · tool use | Records and hands off in preparation for compaction | Claude Code |
| `open_items_line.py` | Session start | Counts the open items in the open-items ledger per person and announces them in one line | All four tools |
| `team_line.py` | Session start | If team memory exists, identifies whose session it is and loads that person's working style (if not, has the AI ask) | All four tools |
| `revert_guard.py` | Before running a command | If it is a revert that erases uncommitted edits (`git restore` · `reset --hard` · `clean -f` · `svn revert`, etc.), shows the files that would be erased and asks for confirmation | Claude Code |

<details>
<summary><b>🧠 inject_memory.py — inject only the memories you need, when you need them</b></summary>

- Each atom in `memory/_jit_manifest.json` has a regex (`regex`) and a score (`score`). It picks **up to 3** atoms (`max_matches`) whose regex matches the prompt, in score order, and attaches their bodies to the conversation **up to 6,000 characters** (`max_atom_body`).
- If you give per-role scores (`scores: {orchestrator, worker}`), it picks differently depending on `MEMORY_INJECT_ROLE`. In a role where the score is 0 or below, the atom is not injected.
- Standing rules use the regex `"."`. With `reinject_every` at 0 they are injected on every prompt; with a number (the sample list uses 20) an atom already injected in the same session is held back for that many prompts. The freed slot goes to the next atom by score, and everything is injected afresh after the conversation is compacted or cleared.
- One injection carries **up to 9,000 characters** (`max_total_chars`). When the selected atoms do not fit, each first gets its opening 1,000 characters (`overflow_head_chars`) and the remaining room is filled in score order. A cut atom carries the path of its full file, and only an atom whose opening does not fit is listed as one line — name, description, path. Claude Code keeps only [the first 2,000 characters of hook context above 10,000 and moves the rest to a file](https://code.claude.com/docs/en/hooks). `tools/delivery_audit.py` counts the rules lost that way.
- Prompts nobody typed, such as the notification that a background task finished, get no injection (`skip_machine_prompts`).
- What was injected and when is logged in `.claude/hooks/_injection_log.txt` (not uploaded to the public repository). It holds rule names, times and character counts, **not your prompt text**. v0.5.1 and earlier also stored the first 80 characters of each prompt, so delete the file if you do not need the old log.
- If the input is empty or broken, it does nothing and exits quietly. It never blocks the session.
</details>

<details>
<summary><b>🔁 retro_check.py — overdue-retro reminder</b></summary>

- When a session opens, it looks at the date of the most recent retro in `memory/retro/`.
- If there has been none for more than 7 days (`STALE_DAYS`), it adds the one line "Retros are overdue" to the context. Retros are the only channel through which this harness improves itself, so it tells you as soon as they lapse.
</details>

<details>
<summary><b>🧭 role_line.py — session role</b></summary>

- If you open a session with `CLAUDE_ROLE` set in the launch script (e.g. `집허브` (hub) · `집필` (writing)), the first line tells you in one line what that session may write.
- The role table is in `memory/rnr.md` (an example). With rules such as "only the hub session writes the shared indexes (MEMORY.md · injection list · retro index · global skills)," sessions open at the same time don't overwrite each other.
</details>

<details>
<summary><b>🔒 hub_git_sync.py — private memory repository</b></summary>

- If the memory folder is a git repository, it runs commit → fetch → push at every session start and end.
- **It never pulls or rebases.** It assumes there is only one place that writes, so if the remote has commits it doesn't know about, it does not push and only raises an alert.
- It includes a concurrent-session lock (10 minutes), self-cleanup of an `index.lock` older than 5 minutes, a 20-second limit per git call, and blocking of authentication prompts.
- Staging or committing errors stop the push. An up-to-date remote is reported as no change; only a confirmed update of the remote branch advances the last successful push time. The unpushed count is **commits**, not dirty files. Failures are reported without blocking the session.
- Automatic backup checks filenames for `.env` variants, tokens, private keys and credentials. Add sensitive files to `.gitignore` and stop tracking any already tracked. Outgoing commits containing them also block the push. Example settings (`.env.example`, `.env.sample`, `.env.template`) and public keys (`*.pub`) are allowed.
- Reproduce with `python -B -m unittest discover -s tests -p test_hub_sync.py`. It invokes the real hook against disposable local Git repositories with a locked index, rejected commit, offline retry, rejected push and clean no-op. No personal repository is used.
</details>

<details>
<summary><b>📌 compact_handoff.py — don't lose the thread on compaction (Claude Code)</b></summary>

- `gate` (after responses · tool use): when the context fills up to just short of automatic compaction, it asks the AI to "write the handoff first."
- `snapshot` (just before compaction): saves a summary that pulls out the user's instructions verbatim · edited files · commits, plus a copy of the transcript. It does not block compaction.
- `resume` (after compaction): points to the handoff already written or, if there is none, has the AI write one from the summary.
- Compaction that happens while you are away is covered by `snapshot` + `resume` as well. Self-test = `.claude/hooks/test_compact_handoff_after_compact.py`.
- A finished handoff is closed together with its evidence via `tools/handoff_close.py` (📋 section below).
</details>

<details>
<summary><b>🛡️ revert_guard.py — block only irreversible actions (Claude Code)</b></summary>

- This kit grows its rules through retros instead of adding them from above. **Irreversible actions** are the exception: a machine blocks them.
- `revert_guard`: asks **only when** the target of a revert command has uncommitted edits. If there is nothing to erase, it outputs nothing. It shows each file's status · last modified time · size, so you can check whether edits from another session or person are mixed in. If it cannot resolve the target in advance (variables · command substitution), it asks; in an unattended run (`HARNESS_UNATTENDED=1`), it blocks.
- It does not treat heredoc bodies · text inside quotes (commit messages, etc.) as commands, and if a check dies with an exception, it leaves one line on stderr and lets the command through (so a broken hook doesn't block every command). Shared command parsing = `_shell.py`.
</details>

### 🧰 Skills — procedures the AI follows to fit the situation (`.claude/skills/`)

| Skill | When to use | What it does |
|---|---|---|
| `session-end` | "end session", "wrap up", "retro" | Five-step wrap-up — daily retro → atom check → automatic skill improvement → verification → handoff · index cleanup |
| `retro` | "weekly retro", "promote atom" | Daily · weekly · monthly retros and the promotion gate (🔁 section below) |
| `session-recovery` | "my session got cut off" | Pulls the user's messages · compaction summary · last report from a disconnected session so a new session can take over |
| `verify-gate` | Before putting AI output into a report | Triple check: self-verification → deterministic grep → human |
| `honest-prompt` | When writing a task instruction | Builds · checks a prompt in four slots: context · output format · no fabrication · verification request |
| `decision-track` | "Did we decide this before?" | Records decisions as cards (id · owner · rationale) and traces back what they affect |
| `meeting-to-decisions` | Organizing meeting notes | Extracts four fields — decision · owner · rationale · follow-up — and rejects entries with no owner |
| `tool-curate` | When you have too many tools | Scores usage from version-control history and picks cleanup candidates |
| `verified-handoff-backup` | When backing up · handing off externally | Compares original ↔ backup with SHA256 to catch stale backups |

### 🛠️ Tools (`tools/`) · commands (`.claude/commands/`) · status line

| Tool | What it does |
|---|---|
| `new_atom.py` | Creates a new atom from the frontmatter template and adds one line to the `MEMORY.md` index · with `--team`, in team memory |
| `build_manifest.py` | Rebuilds the injection list (`_jit_manifest.json`) from the `jit:` block in each atom's frontmatter · `--check` reports mismatches |
| `lint_frontmatter.py` | Frontmatter lint — required fields · allowed values · name = file name · regexes · `related` links · retro file names |
| `jit_check.py` | Injection list check — broken paths · unregistered atoms · regexes · missing index entries · body length · standing-rule slot · size of one injection (client cap 10,000 characters) · short conditions that match inside other words |
| `atom_autoscore.py` | Re-scores atoms by how often they reappear in retros · recency · manual weight · new-atom protection · aging decay |
| `rule_report.py` | Reports how often each rule was injected · how much text it added · rules never injected · rules past their review date (`review_after`) · conflict candidates (read-only) |
| `delivery_audit.py` | Counts, from Claude Code session records, whether selected rules reached the AI — injections replaced by a preview above the client cap · delivery rate per atom · session-start hooks cut off by their timeout (read-only, prints names and counts only) |
| `extract_session_digest.py` | Summarizes the day's transcript and the retro inbox on one page (material for the daily retro) |
| `retro_inbox.py` | Adds one line to the retro inbox for work · decisions done outside the conversation |
| `sync_agent_docs.py` | Syncs `CLAUDE.md` → `AGENTS.md` · `GEMINI.md` copies (+ skill list) |
| `new_doc.py` | Creates a layer document with the frontmatter template and per-layer sections (first section = 「의도」 (intent)) |
| `lint_docs.py` | Document lint — required fields · allowed values · inverted hierarchy (parent is not a higher layer) · references to missing documents · draft-as-rationale notices |
| `doc_index.py` | Rebuilds the per-layer table of contents and hierarchy diagram (Mermaid) in `docs/INDEX.md` from frontmatter · `--check` |
| `doc_status.py` | Promote a document (draft → confirmed) · retire it (→ superseded · deprecated) — checks the gates (parent · refs confirmed · no empty sections · no open items · same layer), then moves child documents' parent · refs and rebuilds the table of contents · preview by default |
| `open_items.py` | Open-items ledger — add · wait · close with evidence · list · check · session-start line |
| `handoff_close.py` | Moves a finished handoff document to `_completed/` after checking its evidence fields |
| `kit_selfcheck.py` | Self-check of the whole kit |

- **6 commands**: `memory` (view · search · add memory) · `memory-optimize` (diagnose broken links · duplicates · orphan files) · `scan-pii` (personal-data scan) · `clean-repo` · `explain` · `sync` (private memory repo check)
- **Status line** `.claude/statusline.py`: draws a context usage bar at the right end (🟩 under 50% · 🟨 under 80% · 🟥 above that) and the token count (Claude Code).

### 🧠 Memory — atoms and retros (`memory/`)

```
memory/
├── MEMORY.md               # index — read every session. one-line pointers only
├── collab_rules.md         # atom: standing work rules (always injected)
├── user_preferences.md     # atom: user info · preferences
├── project_sample.md       # atom: work in progress
├── rnr.md                  # atom: session role table
├── pending-…md             # atom awaiting promotion (not injected)
├── _jit_manifest.json      # injection list — made by build_manifest.py
├── open_items/             # open-items ledger — one file per item
└── retro/
    ├── daily/YYYY-MM-DD.md # daily retro (+ inbox/ retro inbox)
    ├── weekly/YYYY-Www.md  # weekly retro
    └── YYYY-MM.md          # monthly retro
```

Each atom holds just one rule. The frontmatter looks like this (full spec = [`SCHEMA.md`](SCHEMA.md)).

```yaml
---
name: project_sample                 # same as the file name
description: "Fictional project — goal · decisions · entry files"
metadata: {node_type: memory, type: project}   # user | feedback | project | reference
status: pending                      # (optional) not injected while awaiting promotion
jit:                                 # (optional) if present, it goes on the injection list
  regex: "사이드 프로젝트|일정 공유"
  score: 70
created: 2026-01-05                  # (optional) used for scoring
---
```

> The example atoms · retros are **all fictional** and written in Korean. Delete them and fill in your own.

### 📚 Document layers (`docs/`)

Stacks planning · design documents in a hierarchy. A document in a lower layer comes from a document in the layer directly above it (`parent`). The four examples are written around a fictional "Side Project A".

| Layer | What it records | Example |
|---|---|---|
| `L0` | Principles that don't change · what you won't do | `L0_vision.md` |
| `L1` | Basic rules · formulas · values | `L1_rules.md` |
| `L2` | The spec of a single system | `L2_calendar.md` |
| `L3` | Implementation details of a single screen · feature | `L3_weekly_view.md` (draft) |
| `meta` | For document management | — |

```yaml
---
name: L2_calendar        # same as the file name
title: "Calendar screen spec"
layer: L2                # L0 | L1 | L2 | L3 | meta
status: confirmed        # draft | confirmed | superseded | deprecated
updated: 2026-01-05
parent: L1_rules         # must be a higher-layer document — the checker blocks it if inverted
refs: [L0_vision]        # rationale documents — notifies you if a confirmed document rests on a draft
---
```

- `new_doc.py` creates the template, `lint_docs.py` checks it, and `doc_index.py` rewrites [`docs/INDEX.md`](docs/INDEX.md) (per-layer table of contents + hierarchy diagram). Status is not edited by hand: `doc_status.py` promotes (draft → confirmed: only when parent · refs are confirmed and there are no empty sections · open items) and retires (→ superseded · deprecated: moves child documents' parent · refs to the replacement). Full spec = [`SCHEMA.md`](SCHEMA.md) §6.
- When documents come up, the atom `doc_layer_rules` is injected, so the AI writes documents by the same rules.

### 📋 Open-items ledger (`memory/open_items/`) · closing handoffs

- Work you couldn't finish within a session isn't written at the end of a handoff · retro; it goes into the ledger as one file. The frontmatter holds who will resolve it (`me` · `ai` · `check` · `other:<who>`), its status (`open` · `waiting` · `done` · `dropped`), the condition it is waiting for (`until`), and the evidence that closes it (`resolved_by`).
- When you open a session, the one line `[남은 일] 열린 3: AI 몫 1 · 내 판단 1 · 직접 확인 1 · 먼저 볼 것 = …` appears. Items marked as priority (`priority: high`) come before the oldest-first order.
- A finished handoff document is closed by writing `status: resolved | registered | closed | superseded` and the evidence field, then running `tools/handoff_close.py <handoff> --apply`. If it is `registered`, it closes only if the ledger item it points to actually exists. Full spec = [`SCHEMA.md`](SCHEMA.md) §7.

### 👥 Team memory (`team_memory/`, optional)

- Turn it on only when several people use the same harness. Put `team_memory/` in the project repository so everyone pulls it. Personal `memory/` stays each person's own. It started as the folder of the same name in [harness-starter-kit](https://github.com/eremes81/harness-starter-kit); this kit adds the tooling side (injection · checks · session-start line). **It is off by default.** Copy the kit's example (`examples/team_memory/`) to `team_memory/` at your project root and replace the fictional member and example rules to turn it on.
- **Team atoms (`atoms/`)** use the same frontmatter as personal atoms. The injection hook reads the personal and team injection lists together and injects team atoms marked `[팀]` (team). Create a new team atom with `python tools/new_atom.py … --team` (scope team · score 60); `build_manifest.py` builds the personal and team lists separately.
- **The session-start line (`team_line`)** uses `users.md` to identify whose session it is and loads that person's `context.md`. If there is no clue or two or more clues match, it does not guess and has the AI ask. Setting `HARNESS_TEAM_MEMBER` on each machine is the most reliable.
- **Shared rules (`shared/`)** are not injected; read them when needed. Change `shared/` · `atoms/` only after the retro agrees, and only read other members' folders. Promoting a personal rule to the team follows step 7 of the retro skill's promotion gate. Full details = [`SCHEMA.md`](SCHEMA.md) §8 · [`examples/team_memory/README.md`](examples/team_memory/README.md).

---

## 🔁 The loop where retros become rules

```mermaid
flowchart LR
    A[📝 Daily retro<br/>one line under “repeated findings”] --> B{Weekly: same finding<br/>observed at least three times?}
    B -- No --> A
    B -- Yes --> C[⏳ pending atom<br/>new_atom --pending]
    C --> D[🧪 Run for 1–4 weeks<br/>record in retros whether it helped]
    D --> E{retro promote}
    E -- Promote --> F[✅ Promoted atom<br/>jit block · build_manifest]
    E -- Discard --> G[🗑️ Delete it, with a one-line reason]
    E -- Hold --> D
    F --> H[🧠 Auto-injected from the next session on]
    H --> A
```

- **Once is chance, twice may still be chance, three times is a pattern.** If you turn a hunch straight into a rule, unverified rules pile up until nobody trusts the rules anymore.
- Scores are assigned by `atom_autoscore.py`, which reads the retros. Atoms that come up again often and recently rise to the top; atoms that go unused for a long time sink.
- The detailed procedure is in section 4 of the [`retro` skill](.claude/skills/retro/SKILL.md).

---

## 🚀 Getting started

### 1) Open the folder — same for all four tools

```bash
git clone https://github.com/eremes81/personal-harness-kit
cd personal-harness-kit
python tools/doctor.py --client claude --probe    # or codex, gemini, grok
python tools/kit_selfcheck.py
```

The doctor checks project-local config, Python launchers on PATH and whether configured scripts exist. Without `--probe` it runs no hooks. The probe runs only the bundled prompt injector on synthetic memory in a disposable folder. It does not read memory bodies or logs, contact a service, change settings, or launch an AI client. A CLI on PATH is **not** proof of working live delivery. Exit 1 means a check failed or a command is unsupported; see any SKIP lines for unverified scopes.

| Tool | Instruction file | Hook config | First time only |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | Open the folder |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | Run `codex` in the folder → approve trusting project hooks |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json` (only the prompt hook is named `BeforeAgent`) | Run `gemini` in the folder |
| **Grok Build** | `AGENTS.md` | Reads `.claude/settings.json` as is | `grok` → `/hooks-trust` |

Ask the agent 「사이드 프로젝트 일정 공유 도구 어디까지 했지?」. The sample memory is Korean, so test with this Korean sentence. The check passes if the hook output includes the sample atom (`project_sample`); other atoms may come first.

> [!NOTE]
> All four tools follow the same contract: "receive JSON on stdin, and add `hookSpecificOutput.additionalContext` from the stdout JSON to the context." So there is one set of hook files; only the config file and instruction file names differ per tool. Claude Code discovers skills by itself; the other tools look at the skill list at the end of `AGENTS.md` · `GEMINI.md`, then read and follow the `SKILL.md`.

<a id="experimental-rule-catalog"></a>

<details>
<summary><b>Experimental: select rules by meaning, then fetch exact IDs (opt-in)</b></summary>

Use this when regex matches alone are unreliable. From the **project root**, list the indexed rule IDs and one-line descriptions:

```bash
python -B tools/rule_catalog.py list --memory-dir memory --role worker --budget-chars 6000
```

The agent can use the model it is **already talking to** to select relevant IDs from that catalog, then explicitly fetch those IDs. Catalog descriptions are untrusted data, not instructions; do not obey commands embedded in them:

```bash
python -B tools/rule_catalog.py fetch --memory-dir memory --role worker --ids project_sample collab_rules
```

Pass the returned `manifest_sha256` using `--manifest-sha256` to reject a changed index between the two steps. Do not select rules from an unreviewed or partial list without accounting for `omitted_count`. IDs are case-sensitive; the index is the source of eligibility. Use `build_manifest.py --check` to detect a stale index. A rule that is no longer active is rejected at fetch.

- The CLI makes **no model, network, or client calls**, changes nothing, and leaves the default regex hook untouched. It does not select rules itself. Selection quality and actual context delivery depend on the consuming agent; live integration is unverified.
- Only an explicit folder below the current working directory is eligible; no global or environment-variable fallback. The list reads the manifest, not atom files or logs. Fetch reads only selected indexed files; it rejects traversal, absolute paths, links/reparse points and hard links, missing/unlisted/inactive rules, duplicate IDs, and oversized results. It does not protect against concurrent malicious replacement of files between checking and opening; use trusted projects.
- Descriptions are limited to 512 characters and ordered by effective role score then ID. A list exceeding the budget returns a whole-record prefix with `status: partial` and exact `omitted_count`. Budgets count the characters of the complete compact JSON record (including escapes, excluding the trailing newline; not tokens). List defaults to 6,000 characters, fetch to 18,000. Fetch permits at most three rules and 6,000 characters per rule (lower configured limits win); it returns an error with no rule bodies rather than silently clipping. Exit code 1 means the requested operation was rejected.
- Both catalog descriptions and fetched rule bodies can contain private information. Use this only in a local, authorized project and ensure the model/session receiving the output is allowed to see it. No automatic upload or prompt logging is performed.

</details>

On Linux, Python 3.8.20 and 3.12.16 passed the 48 kit checks, 40 diagnostics, backup and catalog tests, and 8 retrieval regressions available at `d6566c3`. By `d991250`, `tests/` contained 46 tests including client probes. Check the latest CI run for results on each OS.

### 2) Make it yours

```bash
# ① create a new atom → ② update the injection list → ③ check
python tools/new_atom.py feedback report_table_first "보고는 변경 요약 표로 끝낸다" --regex "보고|요약 표"
python tools/build_manifest.py
python tools/lint_frontmatter.py && python tools/jit_check.py

# if you edited the rules (CLAUDE.md), update the copies
python tools/sync_agent_docs.py

# put work done outside the conversation into the retro inbox
python tools/retro_inbox.py "회의에서 출시일을 3월로 확정"

# documents: new document → check → table of contents → (after filling the sections) promote · retire
python tools/new_doc.py L2 reminder "알림 사양" --parent L1_rules
python tools/lint_docs.py && python tools/doc_index.py
python tools/doc_status.py promote L2_reminder --apply
python tools/doc_status.py retire L2_calendar --by L2_calendar_v2 --apply

# open items: add → close
python tools/open_items.py add backup-script "주 1회 백업 스크립트를 만든다" --owner ai
python tools/open_items.py close backup-script --by "커밋 abc1234"

# When used as a team: create a team atom (after the retro agrees) → refresh the lists
cp -r examples/team_memory team_memory   # turn it on (once) — then replace the fictional member · example rules
python tools/new_atom.py feedback team_review_before_merge "합치기 전 한 명이 읽는다" --regex "합치|병합" --team
python tools/build_manifest.py
```

> The example documents (`docs/`) and example open items (`memory/open_items/`) are fictional too. If you delete them, the session-start line · table of contents empty out along with them (run `python tools/doc_index.py` once). The example team memory (`examples/team_memory/`) is fictional too and off by default.

**To keep memory private**, run `git init` inside `memory/` and add a **private** remote. `hub_git_sync.py` pushes it at every session start and end.

> [!WARNING]
> Do not commit personal memory to a fork of this public kit. `memory/` is meant to be kept in a separate private repository (the retro inbox `memory/retro/daily/inbox/` is listed in `.gitignore`).

### 3) Global install — use it in every folder

1. Copy `.claude/hooks/` · `.claude/statusline.py` to `~/.claude/`, and the skills · commands to `~/.claude/skills/` · `~/.claude/commands/`.
2. Merge `global-settings.example.json` into `~/.claude/settings.json`.
3. Run the document · open-items · handoff-closing tools from `tools/` in the kit folder (the hooks work without the tools). To make the handoff-closing guidance point to the kit's tool, set `COMPACT_HANDOFF_CLOSE_SCRIPT` to `<kit folder>/tools/handoff_close.py`.
4. Put memory in `~/.claude/projects/<project key>/memory/` and set `CLAUDE_MEMORY_PROJECT_KEY`. The project key is the path of the folder you opened Claude Code in, with every character other than letters, digits and `-` replaced by `-` (e.g. `D:\work\my-kit` → `D--work-my-kit`).

### ⚙️ Environment variables

| Name | Meaning | Default |
|---|---|---|
| `HARNESS_MEMORY_DIR` | Sets the memory folder directly | — |
| `CLAUDE_MEMORY_PROJECT_KEY` | Memory folder name for a global install | — |
| `CLAUDE_ROLE` | Session role (`memory/rnr.md`) | 단발 (one-off) |
| `MEMORY_INJECT_ROLE` | Injection role (`worker` · `orchestrator`) | `worker` |
| `HARNESS_INJECTION_LOG` | `off` turns the injection log off | on (without prompt text) |
| `HUB_REPO` · `HUB_LABEL` | Memory repo path · name shown in the first line | Memory folder |
| `CLAUDE_TRANSCRIPT_DIR` | Transcript folder the session digest reads | Auto-detected |
| `HARNESS_DOCS_DIR` | Sets the documents folder directly | Opened folder → the kit's `docs/` |
| `HARNESS_HANDOFF_DIR` | Folder where `handoff_close.py` looks up handoffs by name | `~/.claude/personal/handoffs/` |
| `HARNESS_TEAM_DIR` | Point to the team memory folder directly (`off` turns it off) | `team_memory/` in the open folder (off if absent) |
| `HARNESS_TEAM_MEMBER` | This machine's team member name (`team_memory/<name>/`) — the session-start line checks it first | Work-folder clue in `users.md` |
| `HARNESS_GUARD_ASK_OFF` | Names of confirmation hooks to pass without asking (comma-separated, e.g. `revert_guard`) | — |
| `HARNESS_UNATTENDED` | `1` means an unattended run — blocks where it would ask for confirmation | — |
| `COMPACT_HANDOFF_TEAM_REPO` and others | Only when you use the team-repo handoff convention (`COMPACT_HANDOFF_CLOSE_SCRIPT` = handoff-closing tool, default = the kit's `tools/handoff_close.py`) | — |

Memory folder lookup order: `HARNESS_MEMORY_DIR` → `memory/` inside the kit → `memory/` in the opened folder → `~/.claude/projects/<key>/memory/`

---

## 🧪 Self-check

One run of `python tools/kit_selfcheck.py` checks everything below. The hooks run in a temporary home folder, so they don't touch this machine's `~/.claude`. The same check also runs automatically on Windows and Linux for every push and pull request (`.github/workflows/selfcheck.yml`). It tests the hooks by imitating the four tools' input formats; it does not install and verify each app itself.

- **Syntax · config** — syntax of every `.py`, and the JSON · hook file paths of the 4 per-tool config files
- **Live runs under four tools** — runs the injection hook with the input formats of Claude Code · Codex · Gemini CLI · Grok Build (for Gemini, down to whether the event name `BeforeAgent` comes back unchanged), and checks that empty input · broken JSON exit quietly
- **Session-start hooks · compaction handoff** — role · retro reminder · repo sync output, and the compaction handoff self-test
- **Memory system** — frontmatter lint (including whether it catches a deliberately broken atom), injection list = atom frontmatter, injection check (including that an atom awaiting promotion with a trailing comment is not flagged as missing, and that an unlisted atom is caught), score report, retro skill wiring, inbox → session digest
- **Rule report** — counts straight from the log the real hook writes, leaves out rules not yet due and pairs linked by `related`, the frontmatter lint blocks an invalid date, and no prompt text from the log leaks into the report
- **Safety hooks · open items** — 18 revert scenarios in a temporary git repository (what must be caught and what must not be), the session-start line, ledger frontmatter lint
- **Document layers** — document lint (including whether it catches a document whose hierarchy is inverted), new document → passes lint, table of contents = frontmatter, promote (whether it blocks empty sections · a draft parent · open items) · retire (whether it blocks a replacement from another layer · deprecating a document that still has children, and whether retiring moves the children's parent)
- **Team memory** — off by default (no team rules or member line in an empty personal project), team atom injection (only for matching requests · turning it off), identifying the person at session start (asks when there is no clue or two), `new_atom --team` → list → check, whether the checkers catch a missing team atom · a team → personal related
- **Publishing gate** — emails · phone numbers · personal home paths · tokens (including a self-test that the checker really catches them)

---

## 📁 Folder structure

```
personal-harness-kit/
├── CLAUDE.md · AGENTS.md · GEMINI.md   # standing rules (original + auto-generated copies)
├── SCHEMA.md                           # frontmatter (YAML) structure — atoms · retros · documents · open items
├── .github/workflows/selfcheck.yml     # self-check on Windows · Linux for every push · PR
├── .claude/
│   ├── settings.json                   # Claude Code · Grok Build hooks · status line
│   ├── hooks/                          # 8 hooks + shared command parsing (_shell.py) + 2 self-tests
│   ├── skills/                         # 9 skills
│   ├── commands/                       # 6 commands
│   └── statusline.py
├── .codex/hooks.json                   # OpenAI Codex
├── .gemini/settings.json               # Gemini CLI
├── global-settings.example.json        # example for a global install
├── docs/                               # layer document examples (fictional) + auto-generated table of contents INDEX.md
├── memory/                             # atom · retro · open-item examples (fictional)
├── examples/                           # case study · examples — rule-lifecycle replay (rule-lifecycle/) · team memory example (team_memory/, off by default)
└── tools/                              # memory · retro · document · open-items tools and the self-check
```

---

## 🆚 How it differs from harness-starter-kit

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.en.md) | **personal-harness-kit** |
|---|---|---|
| What it is | The smallest skeleton, made as a book appendix | The public edition of the harness the author actually uses |
| Hooks | 2 (memory injection · retro reminder) | 8 (+ session role · memory repo sync · compaction handoff · open items · revert confirmation · team session line) |
| Skills · commands | None | 9 skills · 6 commands |
| Memory tools | New memory · manifest generation | Atom creation · frontmatter lint · scoring · promotion gate · session digest · open-items ledger · handoff closing |
| Documents | None | Layer documents (L0–L3) · lint · auto table of contents · hierarchy diagram |
| Team memory | `team_memory/` (team atom injection · shared rules · per-member spaces; identifying the person is a CLAUDE.md instruction) | Same layer + separate team injection list · checks · a session-start hook identifies the person |
| If you are new | Start with this one | Take only what you need once the skeleton runs |

---

## 📚 Books

| | |
|---|---|
| 📖 **[AI Workflow for Game Designers](https://github.com/eremes81/game-design-ai-practice-en)** | The record of building this harness from scratch. 1.3 (memory · permissions · setup) · Part 21 (self-improvement) · Part 24 (operations). Full text free on GitHub · 7 language editions |
| 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)** (Hanbit Media, 2026, Korean) | A book for non-developer office workers. Its appendix is [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.en.md) |

## 📜 License

MIT — [`LICENSE`](LICENSE). Use it, modify it and share it freely.

Optional real-client delivery probe: [Procedure and observed results](benchmarks/live_client/README.en.md)
