# 个人驾驭套件 (Personal Harness Kit)

**🌐 语言：** [한국어 — 原文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · **简体中文** · [繁體中文](README.zh-Hant.md)

📖 本套件出自这本书 → **[游戏策划实务即用的 AI · Claude Code 活用法](https://github.com/eremes81/game-design-ai-practice-zh-hans)**（GitHub 全文免费）

> 一位从业 24 年的游戏策划实际在用的 AI 编程代理个人驾驭系统（harness），去掉个人信息和公司资料后的公开版。
> 每次对话时先注入相关规则，复盘拖延时提醒，对话被压缩时留下交接，并把记忆自动推送到私有仓库。
> 同一个文件夹可直接在 **Claude Code · OpenAI Codex · Gemini CLI · Grok Build** 中运行。

---

## 0. 这是什么套件

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hans.md) | **personal-harness-kit**（本仓库） |
|---|---|---|
| 性质 | 作为书的附录制作的最小骨架 | 作者实际使用的驾驭系统的公开版 |
| 钩子 | 2 个（记忆注入 · 复盘提醒） | 5 个（+ 会话角色 · 记忆仓库同步 · 压缩交接） |
| 技能 | 无 | 9 个（含复盘 · atom 晋升） |
| 如果刚开始 | 从那里开始 | 骨架跑起来后再按需取用 |

## 1. 内容

**钩子**（`.claude/hooks/`）

| 文件 | 何时 | 作用 |
|---|---|---|
| `inject_memory.py` | 每次输入 | 用 `memory/_jit_manifest.json` 中的正则找出与当前对话匹配的记忆（atom）并先行注入 |
| `retro_check.py` | 会话开始 | 上一次复盘拖延时提醒 |
| `role_line.py` | 会话开始 | 注入一行本会话的角色（中枢 · 写作 · 单次）→ `memory/rnr.md` |
| `hub_git_sync.py` | 会话开始 · 结束 | 把记忆文件夹 commit · push 到**私有** git 仓库。远端领先时不推送并发出警告 |
| `compact_handoff.py` | 压缩前后 · 工具使用后 | 压缩前保存记录，压缩后重新注入要接续的内容（仅 Claude Code） |

**技能**（`.claude/skills/`）

| 技能 | 作用 |
|---|---|
| `session-end` | 会话收尾 5 步 — 复盘 · 记忆检查 · 技能改进 · 验证 · 交接 |
| `retro` | 日 · 周 · 月复盘；反复出现的发现 → 待晋升 atom → 度量 → 正式 atom |
| `session-recovery` | 新会话接手断开的会话 |
| `verify-gate` | AI 输出进入决策、数据或报告前的三重验证 |
| `honest-prompt` | 检查工作指令提示词 |
| `decision-track` | 把决策记成卡片（id · 负责人 · 依据） |
| `meeting-to-decisions` | 从会议记录中提取决策 |
| `tool-curate` | 审计不再使用的工具和脚本 |
| `verified-handoff-backup` | 经过验证的备份与交接 |

**规则 · 记忆模板 · 工具**

- `CLAUDE.md` — 常设工作规则。作者实际使用的规则，只删去了事件描述。`AGENTS.md` · `GEMINI.md` 是自动副本。
- `memory/` — 索引（`MEMORY.md`）、3 个示例 atom、1 个待晋升（pending）示例、会话角色表（`rnr.md`）、注入清单（`_jit_manifest.json`）、复盘模板。**全部是虚构示例（韩语）。**
- `tools/kit_selfcheck.py` — 按四个工具的约定实际运行钩子的自检。
- `tools/jit_check.py` — 检查注入清单。
- `tools/sync_agent_docs.py` — 同步指令文件副本。
- `SCHEMA.md` — atom · 复盘 · 注入清单的前置元数据（YAML frontmatter）结构与允许值。
- `tools/new_atom.py` — 新建 atom（含前置元数据和索引中的一行）。
- `tools/build_manifest.py` — 根据 atom 前置元数据的 `jit:` 块重建注入清单。
- `tools/lint_frontmatter.py` — 前置元数据检查（必填字段 · 允许值 · 名称 · 正则 · 链接 · 复盘文件名）。
- `tools/atom_autoscore.py` — 按 atom 在复盘中再次出现的次数与新近度重新打分。
- `tools/extract_session_digest.py` · `tools/retro_inbox.py` — 把当天对话记录与复盘收件箱汇成一页 · 往收件箱加一行（复盘素材）。
- `.claude/commands/` — 6 个命令：`memory` · `memory-optimize` · `scan-pii` · `clean-repo` · `explain` · `sync`（检查私有记忆仓库）。
- `.claude/statusline.py` — 状态栏（上下文用量条，Claude Code）。

## 2. 用法（打开整个文件夹）

1. Python 3.8 以上、git。
2. 克隆本仓库，在该文件夹中启动代理。

| 工具 | 读取的指令文件 | 钩子配置 | 首次一次 |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | 打开文件夹 |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | 在文件夹中运行 `codex` → 同意信任项目钩子 |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json`（仅提示词钩子名为 `BeforeAgent`） | 在文件夹中运行 `gemini` |
| **Grok Build** | `AGENTS.md` | 直接读取 `.claude/settings.json` | `grok` → `/hooks-trust` |

3. 确认：
   - 运行 `python tools/kit_selfcheck.py`，看所有项是否都是 ✅。
   - 向代理提问「사이드 프로젝트 일정 공유 도구 어디까지 했지?」。示例记忆是韩语，请用这句韩语测试。如果示例记忆先出现，就说明成功了。

- 四个工具的钩子用同一约定：从 stdin 接收 JSON，并把 stdout JSON 中的 `hookSpecificOutput.additionalContext` 附加到上下文。因此钩子文件只有一套，各工具只是配置文件和指令文件名不同。
- Claude Code 会自己发现技能。其他工具读取 `AGENTS.md` · `GEMINI.md` 末尾的技能列表，再按 `SKILL.md` 执行。
- `compact_handoff.py` 依赖 Claude Code 的压缩事件和对话记录格式，所以只在 Claude Code 中注册。在其他工具中它会安静地结束。

## 3. 变成你自己的

1. 删除 `memory/` 中的示例，把自己的规则、决策、反馈各写成一个 atom。用 `python tools/new_atom.py <type> <name> "<一行>" --regex "<条件>"` 新建 atom，再按 `python tools/build_manifest.py` → `python tools/lint_frontmatter.py` → `python tools/jit_check.py` 的顺序更新和检查。前置元数据结构见 `SCHEMA.md`，复盘与晋升步骤见 `retro` 技能。
2. 把 `CLAUDE.md` 改成自己的规则后，运行 `python tools/sync_agent_docs.py`。
3. 若要私下保存记忆，在 `memory/` 中 `git init` 并添加**私有**远端，`hub_git_sync.py` 会在每次会话开始和结束时推送。⚠ 不要把个人记忆提交到这个公开套件的 fork。
4. 若要使用会话角色，在启动脚本中设置 `CLAUDE_ROLE`（例如 `집허브` = 中枢）。角色表在 `memory/rnr.md`。

**全局安装**（在任何文件夹中使用）

- 把钩子复制到 `~/.claude/hooks/`，并把 `global-settings.example.json` 合并进 `~/.claude/settings.json`。
- 记忆放在 `~/.claude/projects/<项目键>/memory/`，并把该文件夹名填入 `CLAUDE_MEMORY_PROJECT_KEY`。其他位置用 `HARNESS_MEMORY_DIR`。
- 查找记忆文件夹的顺序：`HARNESS_MEMORY_DIR` → 套件内 `memory/` → 打开的文件夹中的 `memory/` → `~/.claude/projects/<键>/memory/`

## 4. 书

- 📖 **[游戏策划实务即用的 AI · Claude Code 活用法](https://github.com/eremes81/game-design-ai-practice-zh-hans)** — 从零搭建这套驾驭系统的记录（1.3 记忆 · 权限 · 设置，第 21 部分 自我改进，第 24 部分 运营）。GitHub 全文免费 · 7 种语言版本。
- 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)**（Hanbit Media，2026，韩语）— 面向非开发职场人的书，附录是 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hans.md)。

## 5. 许可

MIT — 见 `LICENSE`。可自由使用、修改和分享。
