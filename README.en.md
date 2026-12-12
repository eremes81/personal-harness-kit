# Personal Harness Kit

**🌐 Languages:** [한국어 — Original](README.md) · **English** · [日本語](README.ja.md) · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

📖 The book this kit comes from → **[AI Workflow for Game Designers](https://github.com/eremes81/game-design-ai-practice-en)** (full text free on GitHub)

> The personal AI-coding-agent harness a game designer with 24 years in the industry actually uses, with personal and company data removed.
> Every time you talk to the agent it injects the matching rules first, reminds you when retrospectives fall behind, leaves a handoff when the conversation is compacted, and pushes your memory to a private repository.
> The same folder runs in **Claude Code · OpenAI Codex · Gemini CLI · Grok Build**.

---

## 0. Which kit is this?

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.en.md) | **personal-harness-kit** (this repo) |
|---|---|---|
| What it is | The smallest skeleton, made as a book appendix | The public edition of the harness the author actually runs |
| Hooks | 2 (memory injection · retro reminder) | 5 (+ session role · memory repo sync · compaction handoff) |
| Skills | none | 9 (incl. retro · atom promotion) |
| If you are new | Start there | Take what you need once the skeleton runs |

## 1. What's inside

**Hooks** (`.claude/hooks/`)

| File | When | What it does |
|---|---|---|
| `inject_memory.py` | Every prompt | Finds the memories (atoms) matching the current prompt via regexes in `memory/_jit_manifest.json` and injects them first |
| `retro_check.py` | Session start | Reminds you if the last retrospective is overdue |
| `role_line.py` | Session start | Adds one line stating this session's role (hub · writing · one-off) → `memory/rnr.md` |
| `hub_git_sync.py` | Session start · end | Commits and pushes the memory folder to a **private** git repo. If the remote is ahead, it warns instead of pushing |
| `compact_handoff.py` | Before/after compaction, after tool use | Snapshots the record before compaction and re-injects what to pick up afterwards (Claude Code only) |

**Skills** (`.claude/skills/`)

| Skill | What it does |
|---|---|
| `session-end` | Five-step session wrap-up — retro · memory check · skill improvement · verification · handoff |
| `retro` | Daily · weekly · monthly retros; repeated findings → pending atom → measure → promoted atom |
| `session-recovery` | A new session takes over a disconnected one |
| `verify-gate` | Triple-check AI output before it goes into a decision, data or report |
| `honest-prompt` | Lint a task-instruction prompt |
| `decision-track` | Record decisions as cards (id · owner · rationale) |
| `meeting-to-decisions` | Extract decisions from meeting notes |
| `tool-curate` | Audit unused tools and scripts |
| `verified-handoff-backup` | Verified backup and handoff |

**Rules, memory template, tools**

- `CLAUDE.md` — standing work rules. These are the author's real rules with incident details removed. `AGENTS.md` and `GEMINI.md` are auto-generated copies.
- `memory/` — index (`MEMORY.md`), 3 sample atoms, 1 pending (awaiting promotion) sample, session role table (`rnr.md`), injection list (`_jit_manifest.json`), retro templates. **All fictional examples, written in Korean.**
- `tools/kit_selfcheck.py` — self-check that actually runs the hooks under the four tools' contracts.
- `tools/jit_check.py` — checks the injection list.
- `tools/sync_agent_docs.py` — syncs the instruction-file copies.
- `SCHEMA.md` — the frontmatter (YAML) structure and allowed values for atoms, retros and the injection list.
- `tools/new_atom.py` — creates a new atom (frontmatter and an index line included).
- `tools/build_manifest.py` — rebuilds the injection list from each atom's `jit:` block.
- `tools/lint_frontmatter.py` — frontmatter lint (required fields · allowed values · names · regexes · links · retro file names).
- `tools/atom_autoscore.py` — re-scores atoms by how often and how recently they reappear in retros.
- `tools/extract_session_digest.py` · `tools/retro_inbox.py` — pull the day's transcript and retro inbox into one digest · add a line to the inbox (retro material).
- `.claude/commands/` — 6 commands: `memory` · `memory-optimize` · `scan-pii` · `clean-repo` · `explain` · `sync` (private memory repo check).
- `.claude/statusline.py` — status line (context usage bar, Claude Code).

## 2. Usage (open the folder)

1. Python 3.8+ and git.
2. Clone this repo and start your agent in that folder.

| Tool | Instruction file | Hook config | First time only |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | Open the folder |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | Run `codex` in the folder → approve trusting project hooks |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json` (prompt hook is named `BeforeAgent`) | Run `gemini` in the folder |
| **Grok Build** | `AGENTS.md` | Reads `.claude/settings.json` as is | `grok` → `/hooks-trust` |

3. Check:
   - Run `python tools/kit_selfcheck.py` and confirm every item is ✅.
   - Ask the agent 「사이드 프로젝트 일정 공유 도구 어디까지 했지?」. The sample memory is Korean, so use this Korean sentence. If the sample memory comes up first, it works.

- All four tools use the same hook contract: JSON comes in on stdin, and `hookSpecificOutput.additionalContext` in the stdout JSON is added to the context. So there is one set of hook files; only the config and instruction file names differ per tool.
- Claude Code discovers skills by itself. The other tools read the skill list at the end of `AGENTS.md` / `GEMINI.md` and follow the `SKILL.md`.
- `compact_handoff.py` relies on Claude Code's compaction events and transcript format, so it is registered for Claude Code only. Under other tools it exits quietly.

## 3. Make it yours

1. Delete the samples in `memory/` and write your own rules, decisions and feedback, one per atom. Create each atom with `python tools/new_atom.py <type> <name> "<one line>" --regex "<condition>"`, then update and check with `python tools/build_manifest.py` → `python tools/lint_frontmatter.py` → `python tools/jit_check.py`. The frontmatter structure is in `SCHEMA.md`; the retro and promotion steps are in the `retro` skill.
2. Edit `CLAUDE.md`, then run `python tools/sync_agent_docs.py`.
3. To keep memory private, run `git init` inside `memory/` and add a **private** remote. `hub_git_sync.py` will then push at every session start and end. ⚠ Never commit personal memory to a fork of this public kit.
4. To use session roles, set `CLAUDE_ROLE` in your launch script (e.g. `집허브` = hub). The role table is `memory/rnr.md`.

**Global install** (use from any folder)

- Copy the hooks to `~/.claude/hooks/` and merge `global-settings.example.json` into `~/.claude/settings.json`.
- Put memory in `~/.claude/projects/<project key>/memory/` and set `CLAUDE_MEMORY_PROJECT_KEY` to that folder name. For any other location use `HARNESS_MEMORY_DIR`.
- Memory lookup order: `HARNESS_MEMORY_DIR` → `memory/` inside the kit → `memory/` in the opened folder → `~/.claude/projects/<key>/memory/`

## 4. Books

- 📖 **[AI Workflow for Game Designers](https://github.com/eremes81/game-design-ai-practice-en)** — the record of building this harness from scratch (1.3 memory · permissions · setup, Part 21 self-improvement, Part 24 operations). Full text free on GitHub · 7 language editions.
- 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)** (Hanbit Media, 2026, Korean) — a book for non-developer office workers. Its appendix is [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.en.md).

## 5. License

MIT — see `LICENSE`. Use, modify and share freely.
