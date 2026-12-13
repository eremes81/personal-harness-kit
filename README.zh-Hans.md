<div align="center">

# 🧭 个人驾驭套件 · Personal Harness Kit

**让 AI 编程代理「记住我的规则，并自己不断改进」的工作环境**

一位从业 24 年的游戏策划实际在用的驾驭系统，去掉个人信息和公司资料后的公开版。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-D97757)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-ready-412991)
![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-ready-4285F4)
![Grok Build](https://img.shields.io/badge/Grok_Build-ready-000000)

**🌐 语言：** [한국어 — 原文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · **简体中文** · [繁體中文](README.zh-Hant.md)

</div>

> [!TIP]
> 📖 **本套件出自这本书** — [游戏策划实务即用的 AI · Claude Code 活用法](https://github.com/eremes81/game-design-ai-practice-zh-hans)（GitHub 全文免费 · 7 种语言版本）
> 🧰 **如果是第一次接触**，也可以从最小的骨架 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hans.md) 开始。

**什么时候该停用一条规则？** [用实际钩子复现](examples/rule-lifecycle/README.zh-Hans.md)：检查导出数据的规则误触发在术语表翻译上，替换后再用同样的两个请求验证结果。

---

## ✨ 一览

| | 功能 | 一句话说明 |
|:-:|---|---|
| 🧠 | **只在需要时放入需要的记忆** | 每次输入时，找出与当前对话相符的规则 · 决策 · 反馈（atom），先交给 AI |
| 🔁 | **复盘变成规则的循环** | 同一发现出现至少三次，才考虑列为候选；确认它在实际工作中有用后，再升为正式规则 |
| 📌 | **对话被压缩也不中断** | 长对话即将被压缩前先留下记录，压缩后重新注入接下来要做的事 |
| 🔒 | **记忆存放在私有仓库** | 每次会话开始 · 结束时，把记忆文件夹自动推送到私有 git 仓库 |
| 🧭 | **每个会话一行角色** | 即使同时打开多个会话，也事先定好由谁写共享文件，避免互相覆盖 |
| 🧪 | **会自我检查的套件** | 用四个工具的实际输入格式运行钩子，并确认故意弄坏的输入也能被捕获 |

---

## 🤔 为什么做这个

给 AI 写再多规则，**没被读到的规则就等于不存在**。

作者的实测：规则文件超过 5 万字后被注入上限（6 千字）截断，**后面 89% 从来没有传到 AI 那里。** 所以作者不再继续加规则，而是改为只在需要的时刻放入需要的规则，并通过复盘再次确认这些规则从哪里来、现在是否仍然正确。本套件就是把这两件事——**「及时放入」和「用复盘修正」**——打包在一起。

---

## 🗺️ 一天是怎么运转的

```mermaid
flowchart LR
    A([🌅 会话开始]) --> B[一行角色<br/>role_line]
    A --> C[复盘拖延提醒<br/>retro_check]
    A --> D[记忆仓库同步<br/>hub_git_sync]
    B & C & D --> E{{💬 每次输入时}}
    E --> F[注入相关 atom<br/>inject_memory]
    F --> G[工作]
    G -->|对话变长时| H[压缩前记录 · 压缩后交接<br/>compact_handoff]
    H --> G
    G -->|「结束会话」| I[session-end<br/>5 步收尾]
    I --> J[retro<br/>日复盘 · 晋升候选]
    J --> K([🌙 会话结束 → 推送到仓库])
```

---

## 📦 组成部分

### 🪝 钩子 — 在既定时机自动运行的装置（`.claude/hooks/`）

| 钩子 | 何时 | 作用 | 工具 |
|---|---|---|---|
| `inject_memory.py` | 每次输入 | 找出与对话相符的 atom 并先行注入 | 四个工具都支持 |
| `retro_check.py` | 会话开始 | 上一次复盘拖延超过 7 天时提醒 | 四个工具都支持 |
| `role_line.py` | 会话开始 | 一行本会话的角色 | 四个工具都支持 |
| `hub_git_sync.py` | 会话开始 · 结束 | 把记忆文件夹 commit · push 到私有仓库 | 开始 = 四个工具 · 结束 = Claude Code |
| `compact_handoff.py` | 压缩前 · 后，回复 · 工具使用后 | 为应对压缩而做的记录 · 交接 | Claude Code |

<details>
<summary><b>🧠 inject_memory.py — 只在需要时放入需要的记忆</b></summary>

- `memory/_jit_manifest.json` 中每个 atom 都有正则（`regex`）和分数（`score`）。从正则与提示词匹配的 atom 中按分数高低**最多选 3 个**（`max_matches`），把正文**最多 6 千字**（`max_atom_body`）附加到对话中。
- 如果设置了按角色区分的分数（`scores: {orchestrator, worker}`），就会根据 `MEMORY_INJECT_ROLE` 作出不同选择。在分数为 0 及以下的角色中不注入。
- 常设规则用正则 `"."` 始终注入。
- 什么内容在何时被注入，都记录在 `.claude/hooks/_injection_log.txt`（不上传到公开仓库）。
- 输入为空或已损坏时，什么也不做，安静地结束。不会阻挡会话。
</details>

<details>
<summary><b>🔁 retro_check.py — 复盘拖延提醒</b></summary>

- 打开会话时查看 `memory/retro/` 中最近一次复盘的日期。
- 如果空了超过 7 天（`STALE_DAYS`），就往上下文中放入一行「复盘拖延了」。复盘是这套驾驭系统自我改进的唯一通道，所以一旦中断就立刻提醒。
</details>

<details>
<summary><b>🧭 role_line.py — 会话角色</b></summary>

- 在启动脚本中设置 `CLAUDE_ROLE`，例如 `집허브`（中枢）· `집필`（写作），再打开会话，第一行就会用一句话告诉你这个会话可以写什么。
- 角色表在 `memory/rnr.md`（示例）。例如共享索引（MEMORY.md · 注入清单 · 复盘索引 · 全局技能）只由中枢会话写入，以此避免同时打开的会话互相覆盖。
</details>

<details>
<summary><b>🔒 hub_git_sync.py — 私有记忆仓库</b></summary>

- 如果记忆文件夹是 git 仓库，就在每次会话开始 · 结束时执行 commit → fetch → push。
- **不执行 pull · rebase。** 前提是只有一个地方写入，所以远端有不认识的提交时不推送，只发出警报。
- 内置并发会话锁（10 分钟）、自动清理超过 5 分钟的 `index.lock`、每次 git 调用限时 20 秒、阻止认证窗口弹出。
- 结果显示在会话第一行 `[허브 …] 이번 시작: push 성공 · 미전송 0`。即使失败也不会阻挡会话。
</details>

<details>
<summary><b>📌 compact_handoff.py — 被压缩也不中断（Claude Code）</b></summary>

- `gate`（回复 · 工具使用后）：上下文快要满到自动压缩的临界点时，请 AI「先写交接」。
- `snapshot`（压缩前一刻）：留下摘要（提取用户指令原文 · 修改过的文件 · 提交）和对话记录副本。不阻止压缩。
- `resume`（压缩后）：指向已写好的交接；如果没有，就让 AI 根据摘要写交接。
- 人不在时发生的压缩，也由 `snapshot` + `resume` 补上。自测 = `.claude/hooks/test_compact_handoff_after_compact.py`。
</details>

### 🧰 技能 — AI 根据情境遵循的步骤（`.claude/skills/`）

| 技能 | 何时用 | 作用 |
|---|---|---|
| `session-end` | 「结束会话」「收尾」「复盘」 | 5 步收尾 — 日复盘 → atom 检查 → 技能自动改进 → 验证 → 交接 · 索引整理 |
| `retro` | 「周复盘」「atom 晋升」 | 日 · 周 · 月复盘与晋升闸门（见下方 🔁 节） |
| `session-recovery` | 「会话断了」 | 提取断开会话的用户发言 · 压缩摘要 · 最后报告，由新会话接手 |
| `verify-gate` | 把 AI 结果放进报告之前 | 自我验证 → 确定性 grep → 人工，三重验证 |
| `honest-prompt` | 写工作指令时 | 用上下文 · 输出格式 · 杜绝编造 · 请求验证 4 栏组装并检查提示词 |
| `decision-track` | 「之前定过这个吗？」 | 把决策记成卡片（id · 负责人 · 依据），并反向追踪受影响的地方 |
| `meeting-to-decisions` | 整理会议记录 | 提取决策 · 负责人 · 依据 · 后续四栏，负责人为空则退回 |
| `tool-curate` | 工具变得太多时 | 用版本管理记录给使用度打分，挑出整理候选 |
| `verified-handoff-backup` | 对外备份 · 交接时 | 用 SHA256 比对原件 ↔ 备份，揪出过时的备份 |

### 🛠️ 工具（`tools/`）· 命令（`.claude/commands/`）· 状态栏

| 工具 | 作用 |
|---|---|
| `new_atom.py` | 按前置元数据模板新建 atom，并在 `MEMORY.md` 索引中加一行 |
| `build_manifest.py` | 根据 atom 前置元数据的 `jit:` 块重建注入清单（`_jit_manifest.json`）· 用 `--check` 确认是否不一致 |
| `lint_frontmatter.py` | 前置元数据检查 — 必填字段 · 允许值 · 名称 = 文件名 · 正则 · `related` 链接 · 复盘文件名 |
| `jit_check.py` | 注入清单检查 — 损坏的路径 · 未登记的 atom · 正则 · 索引遗漏 · 正文长度 · 常设规则的位置 |
| `atom_autoscore.py` | 按在复盘中再次出现的次数 · 新近度 · 手动权重 · 新 atom 保护 · 老化衰减重新给 atom 打分 |
| `extract_session_digest.py` | 把当天的对话记录和复盘收件箱汇总成一页（日复盘素材） |
| `retro_inbox.py` | 把对话之外做的事 · 决策往复盘收件箱加一行 |
| `sync_agent_docs.py` | 同步 `CLAUDE.md` → `AGENTS.md` · `GEMINI.md` 副本（+ 技能列表） |
| `kit_selfcheck.py` | 整个套件的自检 |

- **6 个命令**：`memory`（查看 · 搜索 · 添加记忆）· `memory-optimize`（诊断损坏链接 · 重复 · 孤立文件）· `scan-pii`（扫描个人信息）· `clean-repo` · `explain` · `sync`（检查私有记忆仓库）
- **状态栏** `.claude/statusline.py`：在最右侧画出上下文用量条（🟩 低于 50% · 🟨 低于 80% · 🟥 更高）和 token 数（Claude Code）。

### 🧠 记忆 — atom 与复盘（`memory/`）

```
memory/
├── MEMORY.md               # 索引 — 每次会话都会读取。只放一行指针
├── collab_rules.md         # atom：常设工作规则（始终注入）
├── user_preferences.md     # atom：用户信息 · 偏好
├── project_sample.md       # atom：进行中的工作
├── rnr.md                  # atom：会话角色表
├── pending-…md             # 待晋升 atom（不注入）
├── _jit_manifest.json      # 注入清单 — 由 build_manifest.py 生成
└── retro/
    ├── daily/YYYY-MM-DD.md # 日复盘（+ inbox/ 收件箱）
    ├── weekly/YYYY-Www.md  # 周复盘
    └── YYYY-MM.md          # 月复盘
```

一个 atom 只放一条规则。前置元数据的格式如下（完整说明 = [`SCHEMA.md`](SCHEMA.md)）。

```yaml
---
name: project_sample                 # 与文件名相同
description: "虚构项目 — 目标 · 决策 · 入口文件"
metadata: {node_type: memory, type: project}   # user | feedback | project | reference
status: pending                      # （可选）待晋升时不注入
jit:                                 # （可选）有这一块就会列入注入清单
  regex: "사이드 프로젝트|일정 공유"
  score: 70
created: 2026-01-05                  # （可选）用于计算分数
---
```

> 示例 atom · 复盘**全部是虚构的**，并且用韩语写成。删掉后填上你自己的内容即可。

---

## 🔁 复盘变成规则的循环

```mermaid
flowchart LR
    A[📝 日复盘<br/>一行「反复出现的发现」] --> B{周复盘：同一发现是否<br/>出现至少三次？}
    B -- 否 --> A
    B -- 是 --> C[⏳ 待晋升 atom<br/>new_atom --pending]
    C --> D[🧪 运行 1~4 周<br/>在复盘中记录是否有用]
    D --> E{retro promote}
    E -- 晋升 --> F[✅ 正式 atom<br/>jit 块 · build_manifest]
    E -- 废弃 --> G[🗑️ 删除并写一行理由]
    E -- 暂缓 --> D
    F --> H[🧠 从下一个会话起自动注入]
    H --> A
```

- **一次是偶然，两次也可能是偶然，三次就是模式。** 如果把直觉直接变成规则，未经验证的规则就会越积越多，最后谁也不再相信规则。
- 分数由 `atom_autoscore.py` 读取复盘后打出。经常且最近再次出现的 atom 会排到上面，长期没用到的 atom 会降下去。
- 详细步骤见 [`retro` 技能](.claude/skills/retro/SKILL.md) 第 4 节。

---

## 🚀 开始使用

### 1) 打开整个文件夹 — 四个工具通用

```bash
git clone https://github.com/eremes81/personal-harness-kit
cd personal-harness-kit
python tools/kit_selfcheck.py      # 所有项都是 ✅ 就准备好了
```

| 工具 | 读取的指令文件 | 钩子配置 | 首次一次 |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | 打开文件夹 |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | 在文件夹中运行 `codex` → 同意信任项目钩子 |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json`（仅提示词钩子名为 `BeforeAgent`） | 在文件夹中运行 `gemini` |
| **Grok Build** | `AGENTS.md` | 直接读取 `.claude/settings.json` | `grok` → `/hooks-trust` |

向代理提问「사이드 프로젝트 일정 공유 도구 어디까지 했지?」。示例记忆是韩语，所以用这句韩语来测试。钩子输出包含示例 atom（`project_sample`）即表示通过，其他 atom 可以排在前面。

> [!NOTE]
> 四个工具都使用同一约定：「从 stdin 接收 JSON，并把 stdout JSON 中的 `hookSpecificOutput.additionalContext` 附加到上下文」。因此钩子文件只有一套，各工具只是配置文件和指令文件名不同。Claude Code 会自己发现技能，其他工具则查看 `AGENTS.md` · `GEMINI.md` 末尾的技能列表，读取 `SKILL.md` 并按其执行。

### 2) 变成你自己的

```bash
# ① 新建 atom → ② 更新注入清单 → ③ 检查
python tools/new_atom.py feedback report_table_first "보고는 변경 요약 표로 끝낸다" --regex "보고|요약 표"
python tools/build_manifest.py
python tools/lint_frontmatter.py && python tools/jit_check.py

# 修改了规则（CLAUDE.md）后更新副本
python tools/sync_agent_docs.py

# 把对话之外做的事放进复盘收件箱
python tools/retro_inbox.py "회의에서 출시일을 3월로 확정"
```

**若要私下保存记忆**，在 `memory/` 中 `git init` 并添加**私有**远端。`hub_git_sync.py` 会在每次会话开始 · 结束时推送。

> [!WARNING]
> 不要把个人记忆提交到这个公开套件的 fork。前提是把 `memory/` 作为单独的私有仓库保管（复盘收件箱 `memory/retro/daily/inbox/` 已写入 `.gitignore`）。

### 3) 全局安装 — 在任何文件夹中使用

1. 把 `.claude/hooks/` · `.claude/statusline.py` 复制到 `~/.claude/`，把技能 · 命令复制到 `~/.claude/skills/` · `~/.claude/commands/`。
2. 把 `global-settings.example.json` 合并进 `~/.claude/settings.json`。
3. 记忆放在 `~/.claude/projects/<项目键>/memory/`，并设置 `CLAUDE_MEMORY_PROJECT_KEY`。项目键是把打开 Claude Code 的文件夹路径中字母数字 · `-` 以外的字符换成 `-` 后得到的名称（例：`D:\work\my-kit` → `D--work-my-kit`）。

### ⚙️ 环境变量

| 名称 | 含义 | 默认 |
|---|---|---|
| `HARNESS_MEMORY_DIR` | 直接指定记忆文件夹 | — |
| `CLAUDE_MEMORY_PROJECT_KEY` | 全局安装时的记忆文件夹名 | — |
| `CLAUDE_ROLE` | 会话角色（`memory/rnr.md`） | 단발（单次） |
| `MEMORY_INJECT_ROLE` | 注入角色（`worker` · `orchestrator`） | `worker` |
| `HUB_REPO` · `HUB_LABEL` | 记忆仓库路径 · 第一行的显示名 | 记忆文件夹 |
| `CLAUDE_TRANSCRIPT_DIR` | 会话摘要要读取的对话记录文件夹 | 自动查找 |
| `COMPACT_HANDOFF_TEAM_REPO` 等 | 仅在使用团队仓库交接约定时 | — |

查找记忆文件夹的顺序：`HARNESS_MEMORY_DIR` → 套件内 `memory/` → 打开的文件夹中的 `memory/` → `~/.claude/projects/<键>/memory/`

---

## 🧪 自检

运行一次 `python tools/kit_selfcheck.py` 就能检查下面全部项目。钩子在临时主目录中运行，不会动到这台电脑的 `~/.claude`。

- **语法 · 配置** — 所有 `.py` 的语法，各工具 4 种配置的 JSON · 钩子文件路径
- **四个工具实际运行** — 用 Claude Code · Codex · Gemini CLI · Grok Build 的输入格式运行注入钩子（Gemini 还检查是否原样返回事件名 `BeforeAgent`），以及空输入 · 损坏的 JSON 是否安静结束
- **会话开始钩子 · 压缩交接** — 角色 · 复盘提醒 · 仓库同步的输出，压缩交接自测
- **记忆系统** — 前置元数据检查（包括能否捕获故意弄坏的 atom）、注入清单 = atom 前置元数据、注入检查、分数报告、复盘技能衔接、收件箱 → 会话摘要
- **公开闸门** — 邮箱 · 电话号码 · 个人主目录路径 · 令牌（包括检查器是否真的能捕获的自测）

---

## 📁 文件夹结构

```
personal-harness-kit/
├── CLAUDE.md · AGENTS.md · GEMINI.md   # 常设规则（原文 + 自动副本）
├── SCHEMA.md                           # 前置元数据（YAML frontmatter）结构
├── .claude/
│   ├── settings.json                   # Claude Code · Grok Build 钩子 · 状态栏
│   ├── hooks/                          # 5 个钩子 + 压缩交接自测
│   ├── skills/                         # 9 个技能
│   ├── commands/                       # 6 个命令
│   └── statusline.py
├── .codex/hooks.json                   # OpenAI Codex
├── .gemini/settings.json               # Gemini CLI
├── global-settings.example.json        # 全局安装用示例
├── memory/                             # atom · 复盘示例（虚构）
└── tools/                              # 记忆 · 复盘工具与自检
```

---

## 🆚 与 harness-starter-kit 有什么不同

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hans.md) | **personal-harness-kit** |
|---|---|---|
| 性质 | 作为书的附录制作的最小骨架 | 作者实际使用的驾驭系统的公开版 |
| 钩子 | 2 个（记忆注入 · 复盘提醒） | 5 个（+ 会话角色 · 记忆仓库同步 · 压缩交接） |
| 技能 · 命令 | 无 | 9 个技能 · 6 个命令 |
| 记忆工具 | 新建记忆 · 生成清单 | 新建 atom · 前置元数据检查 · 打分 · 晋升闸门 · 会话摘要 |
| 如果刚开始 | 从这里开始 | 骨架跑起来后再按需取用 |

---

## 📚 书

| | |
|---|---|
| 📖 **[游戏策划实务即用的 AI · Claude Code 活用法](https://github.com/eremes81/game-design-ai-practice-zh-hans)** | 从零开始搭建这套驾驭系统的记录。1.3（记忆 · 权限 · 设置）· 第 21 部分（自我改进）· 第 24 部分（运营）。GitHub 全文免费 · 7 种语言版本 |
| 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)**（Hanbit Media，2026，韩语） | 面向非开发职场人的书。附录是 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hans.md) |

## 📜 许可

MIT — [`LICENSE`](LICENSE)。可自由使用、修改和分享。
