<div align="center">

# 🧭 个人驾驭套件 · Personal Harness Kit

**只在需要时为 AI 编程代理载入相关规则的驾驭套件**

一位从业 24 年的游戏策划实际在用的驾驭系统，去掉个人信息和公司资料后的公开版。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-D97757)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-ready-412991)
![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-ready-4285F4)
![Grok Build](https://img.shields.io/badge/Grok_Build-ready-000000)

**🌐 语言：** [한국어 — 原文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [Tiếng Việt](README.vi.md) · **简体中文** · [繁體中文](README.zh-Hant.md)

</div>

> [!TIP]
> 💛 **如果对你有帮助，欢迎购书支持** — [《AI Workflow for Game Designers》](https://www.amazon.com/dp/B0H421TWBM)（Amazon Kindle 英文版）
>
> 📖 **本套件出自这本书** — [游戏策划实务即用的 AI · Claude Code 活用法](https://github.com/eremes81/game-design-ai-practice-zh-hans)（GitHub 全文免费 · 7 种语言版本）
> 🧰 **如果是第一次接触**，也可以从最小的骨架 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hans.md) 开始。
>
> 🥚 **作者的 YouTube 频道** — [AI-K-Eggman](https://www.youtube.com/@AI-K-Eggman)（以搞笑方式切入的一种方法）

**什么时候该停用一条规则？** [用实际钩子复现](examples/rule-lifecycle/README.zh-Hans.md)：检查导出数据的规则误触发在术语表翻译上，替换后再用同样的两个请求验证结果。

---

## 🚀 5 分钟入门：验证第一条规则

此流程假定已安装 Claude Code。请使用全新的克隆目录，不启用全局钩子或个人记忆。

```bash
git clone https://github.com/eremes81/personal-harness-kit.git
cd personal-harness-kit
python tools/kit_selfcheck.py
```

在同一目录运行 `claude`，分别在两个新会话中发送下列提示。

| Prompt | 预期结果 |
|---|---|
| `사이드 프로젝트 일정 공유 도구 어디까지 했지?` | 包含 `project_sample` |
| `오늘은 테스트만 합니다.` | 不包含 `project_sample`（可以出现 `collab_rules`） |

请查看[钩子结果](https://code.claude.com/docs/en/hooks#debug-hooks)的 `additionalContext`，而不是模型的回复。通过自检不等于实际客户端已成功注入。

## ✨ 一览

| | 功能 | 一句话说明 |
|:-:|---|---|
| 🧠 | **只在需要时放入需要的记忆** | 每次输入时，找出与当前对话相符的规则 · 决策 · 反馈（atom），先交给 AI |
| 🔁 | **复盘变成规则的循环** | 同一发现出现至少三次，才考虑列为候选；确认它在实际工作中有用后，再升为正式规则 |
| 📌 | **对话被压缩也不中断** | 长对话即将被压缩前先留下记录，压缩后重新注入接下来要做的事 |
| 🔒 | **记忆存放在私有仓库** | 每次会话开始 · 结束时，把记忆文件夹自动推送到私有 git 仓库 |
| 🧭 | **每个会话一行角色** | 即使同时打开多个会话，也事先定好由谁写共享文件，避免互相覆盖 |
| 📚 | **把文档按层级堆叠** | 把策划 · 设计文档从原则（L0）到实现细节（L3）分成不同的层；层级倒置，或已确认的文档以草稿为依据时，由检查器捕获 |
| 📋 | **待办台账** | 没做完的事每项一个文件，每次打开会话时用一行显示每个人的数量。没有依据就不能关闭 |
| 👥 | **团队共享的记忆（可选）** | 把团队规则（`team_memory/`）与个人规则一起注入；会话开始时识别这是谁的会话，并载入此人的协作风格。识别不了就让 AI 询问 |
| 🛡️ | **只拦截无法撤销的操作** | 会删除未提交修改的还原会先列出将被删除的文件，并需要确认 |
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
    A --> L[一行待办<br/>open_items_line]
    A --> T[识别团队成员 · 协作风格<br/>team_line]
    B & C & D & L & T --> E{{💬 每次输入时}}
    E --> F[注入相关 atom<br/>inject_memory]
    F --> G[工作]
    G -->|还原| S[还原确认<br/>revert_guard]
    S --> G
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
| `inject_memory.py` | 每次输入 | 找出与对话相符的 atom（个人 · 团队） 并先行注入 | 四个工具都支持 |
| `retro_check.py` | 会话开始 | 上一次复盘拖延超过 7 天时提醒 | 四个工具都支持 |
| `role_line.py` | 会话开始 | 一行本会话的角色 | 四个工具都支持 |
| `hub_git_sync.py` | 会话开始 · 结束 | 把记忆文件夹 commit · push 到私有仓库 | 开始 = 四个工具 · 结束 = Claude Code |
| `compact_handoff.py` | 压缩前 · 后，回复 · 工具使用后 | 为应对压缩而做的记录 · 交接 | Claude Code |
| `open_items_line.py` | 会话开始 | 按人统计待办台账中未关闭的项，用一行提示 | 四个工具都支持 |
| `team_line.py` | 会话开始 | 有团队记忆时识别这是谁的会话，并载入此人的协作风格（不知道就让 AI 询问） | 四个工具都支持 |
| `revert_guard.py` | 命令执行前 | 若是会删除未提交修改的还原（`git restore` · `reset --hard` · `clean -f` · `svn revert` 等），列出将被删除的文件并请求确认 | Claude Code |

<details>
<summary><b>🧠 inject_memory.py — 只在需要时放入需要的记忆</b></summary>

- `memory/_jit_manifest.json` 中每个 atom 都有正则（`regex`）和分数（`score`）。从正则与提示词匹配的 atom 中按分数高低**最多选 3 个**（`max_matches`），把正文**最多 6 千字**（`max_atom_body`）附加到对话中。
- 如果设置了按角色区分的分数（`scores: {orchestrator, worker}`），就会根据 `MEMORY_INJECT_ROLE` 作出不同选择。在分数为 0 及以下的角色中不注入。
- 常设规则使用正则表达式 `"."`。`reinject_every` 为 0 时每次都注入。示例值为 20，同一会话中已注入的 atom 会在 20 次输入后重新参与选择。空位由得分次高的 atom 补上。压缩或清空对话后重新计数。
- 每次最多注入 9,000 个字符（`max_total_chars`）。空间不足时，先保留每个 atom 的前 1,000 个字符（`overflow_head_chars`），再按得分顺序填满剩余空间。截断的 atom 会附上完整文件的路径。只有连开头也放不下时，才用一行列出名称、说明和路径。Claude Code 会[将超过 10,000 个字符的输出存入文件，只显示前 2,000 个字符](https://code.claude.com/docs/en/hooks)。可用 `tools/delivery_audit.py` 统计因此遗漏的规则。
- 后台任务完成通知等自动生成的输入不会触发注入（`skip_machine_prompts`）。
- 什么内容在何时被注入，都记录在 `.claude/hooks/_injection_log.txt`（不上传到公开仓库）。只记录规则名、时间和字数，**不记录请求内容**。v0.5.1 及更早版本还会记录请求的前 80 个字符；如不需要旧记录，请删除该文件。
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
- 暂存或提交失败时停止推送。与远端一致时显示无变化，只有远端分支实际更新后才刷新上次推送成功的时间。未推送数量按提交计。失败也不会阻塞会话。输出示例为 `이번 시작: 변경 없음 — 원격과 동일 · 미전송 커밋 0`。
</details>

<details>
<summary><b>📌 compact_handoff.py — 被压缩也不中断（Claude Code）</b></summary>

- `gate`（回复 · 工具使用后）：上下文快要满到自动压缩的临界点时，请 AI「先写交接」。
- `snapshot`（压缩前一刻）：留下摘要（提取用户指令原文 · 修改过的文件 · 提交）和对话记录副本。不阻止压缩。
- `resume`（压缩后）：指向已写好的交接；如果没有，就让 AI 根据摘要写交接。
- 人不在时发生的压缩，也由 `snapshot` + `resume` 补上。自测 = `.claude/hooks/test_compact_handoff_after_compact.py`。
- 用完的交接用 `tools/handoff_close.py` 连同依据一起关闭（见下方 📋 节）。
</details>

<details>
<summary><b>🛡️ revert_guard.py — 只拦截无法撤销的操作（Claude Code）</b></summary>

- 本套件不从上面附加规则，而是通过复盘让规则长出来。不过**无法撤销的操作**是例外，由机器拦截。
- `revert_guard`：只有在还原命令的对象中**确实有**未提交的修改时才询问。没有要删除的东西时什么也不输出。会列出每个文件的状态 · 最后修改时间 · 大小，便于确认其中是否混有其他会话或其他人的修改。无法事先解析对象时（变量 · 命令替换）会询问；若是无人值守运行（`HARNESS_UNATTENDED=1`）则拦截。
- 它不把 heredoc 正文 · 引号内的文字（提交信息等）当作命令；判定因异常而中断时，在 stderr 留一行后放行（以免坏掉的钩子拦住所有命令）。共用的命令解析 = `_shell.py`。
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
| `new_atom.py` | 按前置元数据模板新建 atom，并在 `MEMORY.md` 索引中加一行 · 加 `--team` 则建在团队记忆中 |
| `build_manifest.py` | 根据 atom 前置元数据的 `jit:` 块重建注入清单（`_jit_manifest.json`）· 用 `--check` 确认是否不一致 |
| `lint_frontmatter.py` | 前置元数据检查 — 必填字段 · 允许值 · 名称 = 文件名 · 正则 · `related` 链接 · 复盘文件名 |
| `jit_check.py` | 注入清单检查 — 损坏的路径 · 未登记的 atom · 正则 · 索引遗漏 · 正文长度 · 常设规则的位置 · 单次注入量（上限 10,000 个字符）· 会匹配其他单词片段的短条件 |
| `atom_autoscore.py` | 按在复盘中再次出现的次数 · 新近度 · 手动权重 · 新 atom 保护 · 老化衰减重新给 atom 打分 |
| `rule_report.py` | 报告每条规则的注入次数 · 注入的文字量 · 从未注入的规则 · 已到复查日期（`review_after`）的规则 · 冲突候选（只读） |
| `delivery_audit.py` | 从会话记录统计被替换为预览的次数、各 atom 的送达率及会话启动钩子的超时次数（只读，仅输出名称和统计数字） |
| `extract_session_digest.py` | 把当天的对话记录和复盘收件箱汇总成一页（日复盘素材） |
| `retro_inbox.py` | 把对话之外做的事 · 决策往复盘收件箱加一行 |
| `sync_agent_docs.py` | 同步 `CLAUDE.md` → `AGENTS.md` · `GEMINI.md` 副本（+ 技能列表） |
| `new_doc.py` | 用前置元数据模板和按层划分的节（第一节 = 「의도」（意图））新建分层文档 |
| `lint_docs.py` | 文档检查 — 必填字段 · 允许值 · 层级倒置（parent 不是更上层）· 引用不存在的文档 · 以草稿为依据的提醒 |
| `doc_index.py` | 根据前置元数据重建 `docs/INDEX.md` 的分层目录和层级图（Mermaid）· `--check` |
| `doc_status.py` | 文档升级（草稿 → 已确认）· 降级（→ 已被取代 · 已废弃）— 先检查关卡（上层文档 · 依据已确认 · 无空节 · 无未结待办 · 同一层），再迁移下层文档的 parent · refs 并重建目录 · 默认只预览 |
| `open_items.py` | 待办台账 — 添加 · 等待 · 附依据关闭 · 列表 · 检查 · 会话开始的一行 |
| `handoff_close.py` | 确认依据字段后，把用完的交接文档移到 `_completed/` |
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
├── open_items/             # 待办台账 — 每项一个文件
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

### 📚 文档分层（`docs/`）

把策划 · 设计文档按层级堆叠。下层文档出自紧邻的上一层文档（`parent`）。四个示例是按虚构的「业余项目 A」写成的。

| 层 | 写什么 | 示例 |
|---|---|---|
| `L0` | 不变的原则 · 不做的事 | `L0_vision.md` |
| `L1` | 基本规则 · 公式 · 数值 | `L1_rules.md` |
| `L2` | 单个系统的规格 | `L2_calendar.md` |
| `L3` | 单个界面 · 功能的实现细节 | `L3_weekly_view.md`（草稿） |
| `meta` | 文档管理用 | — |

```yaml
---
name: L2_calendar        # 与文件名相同
title: "日历界面规格"
layer: L2                # L0 | L1 | L2 | L3 | meta
status: confirmed        # draft | confirmed | superseded | deprecated
updated: 2026-01-05
parent: L1_rules         # 必须是更上层的文档 — 倒置时检查器会拦截
refs: [L0_vision]        # 依据文档 — 已确认的文档以草稿为依据时会提醒
---
```

- `new_doc.py` 生成模板，`lint_docs.py` 检查，`doc_index.py` 重写 [`docs/INDEX.md`](docs/INDEX.md)（分层目录 + 层级图）。状态不手改，用 `doc_status.py` 升级（草稿 → 已确认：仅当上层文档 · 依据已确认且没有空节 · 未结待办时）和降级（→ 已被取代 · 已废弃：把下层文档的 parent · refs 迁到替代文档）。完整说明 = [`SCHEMA.md`](SCHEMA.md) §6。
- 一谈到文档，就会注入 atom `doc_layer_rules`，让 AI 也按同样的规则写文档。

### 📋 待办台账（`memory/open_items/`）· 关闭交接

- 会话内没做完的事，不写在交接 · 复盘的末尾，而是作为一个文件放进台账。在前置元数据中写明负责解决的人（`me` · `ai` · `check` · `other:<谁>`）、状态（`open` · `waiting` · `done` · `dropped`）、等待的条件（`until`）和关闭的依据（`resolved_by`）。
- 打开会话时会出现一行 `[남은 일] 열린 3: AI 몫 1 · 내 판단 1 · 직접 확인 1 · 먼저 볼 것 = …`。带优先标记（`priority: high`）的项排在按从旧到新排序的项之前。
- 用完的交接文档写上 `status: resolved | registered | closed | superseded` 和依据字段，再用 `tools/handoff_close.py <交接> --apply` 关闭。若是 `registered`，所指向的台账项必须真实存在才能关闭。完整说明 = [`SCHEMA.md`](SCHEMA.md) §7。

### 👥 团队记忆（`team_memory/`，可选）

- 只有多人使用同一套 harness 时才开启。把 `team_memory/` 放进项目仓库，大家一起拉取。个人 `memory/` 仍归各自所有。最早来自 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) 中的同名文件夹，本工具包补上了工具这一侧（注入 · 检查 · 会话开始行）。**默认关闭。**把工具包的示例（`examples/team_memory/`）复制到项目根目录作为 `team_memory/`，并按团队改掉虚构成员和示例规则后即可开启。
- **团队 atom（`atoms/`）** 与个人 atom 使用相同的前置元数据。注入钩子同时读取个人和团队的注入清单，团队 atom 带 `[팀]`（团队）标记注入。新建团队 atom 用 `python tools/new_atom.py … --team`（范围 团队 · 分数 60），清单由 `build_manifest.py` 分别为个人和团队生成。
- **会话开始行（`team_line`）** 用 `users.md` 识别这是谁的会话，并载入此人的 `context.md`。没有线索或有两个以上匹配时，不去猜测而是让 AI 询问。在每台电脑上设置 `HARNESS_TEAM_MEMBER` 最可靠。
- **共同规则（`shared/`）** 不注入，需要时再读。`shared/` · `atoms/` 只在复盘达成一致后才修改，其他成员的文件夹只读。把个人规则升为团队规则，走复盘技能晋升闸门的第 7 步。完整说明 = [`SCHEMA.md`](SCHEMA.md) §8 · [`examples/team_memory/README.md`](examples/team_memory/README.md)。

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

**实验功能（可选）：** [根据规则描述选择 ID，再按所选 ID 获取正文](README.en.md#experimental-rule-catalog)（英文说明）。默认不启用。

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

# 文档：新建文档 → 检查 → 目录 →（填好各节后）升级 · 降级
python tools/new_doc.py L2 reminder "알림 사양" --parent L1_rules
python tools/lint_docs.py && python tools/doc_index.py
python tools/doc_status.py promote L2_reminder --apply
python tools/doc_status.py retire L2_calendar --by L2_calendar_v2 --apply

# 待办：添加 → 关闭
python tools/open_items.py add backup-script "주 1회 백업 스크립트를 만든다" --owner ai
python tools/open_items.py close backup-script --by "커밋 abc1234"

# 团队使用时：新建团队 atom（复盘达成一致后）→ 更新清单
cp -r examples/team_memory team_memory   # 开启（首次一次）— 然后改掉虚构成员 · 示例规则
python tools/new_atom.py feedback team_review_before_merge "합치기 전 한 명이 읽는다" --regex "합치|병합" --team
python tools/build_manifest.py
```

> 示例文档（`docs/`）和示例待办（`memory/open_items/`）也是虚构的。删掉后，会话开始的那一行 · 目录也会一起清空（运行一次 `python tools/doc_index.py`）。示例团队记忆（`examples/team_memory/`）也是虚构的，默认关闭。

**若要私下保存记忆**，在 `memory/` 中 `git init` 并添加**私有**远端。`hub_git_sync.py` 会在每次会话开始 · 结束时推送。

> [!WARNING]
> 不要把个人记忆提交到这个公开套件的 fork。前提是把 `memory/` 作为单独的私有仓库保管（复盘收件箱 `memory/retro/daily/inbox/` 已写入 `.gitignore`）。

### 3) 全局安装 — 在任何文件夹中使用

1. 把 `.claude/hooks/` · `.claude/statusline.py` 复制到 `~/.claude/`，把技能 · 命令复制到 `~/.claude/skills/` · `~/.claude/commands/`。
2. 把 `global-settings.example.json` 合并进 `~/.claude/settings.json`。
3. 文档 · 待办 · 关闭交接的工具在套件文件夹的 `tools/` 中运行（钩子不依赖这些工具也能运行）。若要让关闭交接的提示指向套件工具，就在 `COMPACT_HANDOFF_CLOSE_SCRIPT` 中填入 `<套件文件夹>/tools/handoff_close.py`。
4. 记忆放在 `~/.claude/projects/<项目键>/memory/`，并设置 `CLAUDE_MEMORY_PROJECT_KEY`。项目键是把打开 Claude Code 的文件夹路径中字母数字 · `-` 以外的字符换成 `-` 后得到的名称（例：`D:\work\my-kit` → `D--work-my-kit`）。

### ⚙️ 环境变量

| 名称 | 含义 | 默认 |
|---|---|---|
| `HARNESS_MEMORY_DIR` | 直接指定记忆文件夹 | — |
| `CLAUDE_MEMORY_PROJECT_KEY` | 全局安装时的记忆文件夹名 | — |
| `CLAUDE_ROLE` | 会话角色（`memory/rnr.md`） | 단발（单次） |
| `MEMORY_INJECT_ROLE` | 注入角色（`worker` · `orchestrator`） | `worker` |
| `HARNESS_INJECTION_LOG` | `off` 表示不保留注入记录 | 保留（不含请求内容） |
| `HUB_REPO` · `HUB_LABEL` | 记忆仓库路径 · 第一行的显示名 | 记忆文件夹 |
| `CLAUDE_TRANSCRIPT_DIR` | 会话摘要要读取的对话记录文件夹 | 自动查找 |
| `HARNESS_DOCS_DIR` | 直接指定文档文件夹 | 打开的文件夹 → 套件的 `docs/` |
| `HARNESS_HANDOFF_DIR` | `handoff_close.py` 按名称查找交接的文件夹 | `~/.claude/personal/handoffs/` |
| `HARNESS_TEAM_DIR` | 直接指定团队记忆文件夹（`off` 为关闭） | 打开的文件夹中的 `team_memory/`（没有则关闭） |
| `HARNESS_TEAM_MEMBER` | 这台电脑的团队成员名（`team_memory/<名字>/`）— 会话开始行最先查看 | `users.md` 中的工作文件夹线索 |
| `HARNESS_GUARD_ASK_OFF` | 不询问直接放行的确认钩子名（逗号分隔，例：`revert_guard`） | — |
| `HARNESS_UNATTENDED` | 为 `1` 时表示无人值守运行 — 在需要确认处拦截 | — |
| `COMPACT_HANDOFF_TEAM_REPO` 等 | 仅在使用团队仓库交接约定时（`COMPACT_HANDOFF_CLOSE_SCRIPT` = 关闭交接的工具，默认 = 套件的 `tools/handoff_close.py`） | — |

查找记忆文件夹的顺序：`HARNESS_MEMORY_DIR` → 套件内 `memory/` → 打开的文件夹中的 `memory/` → `~/.claude/projects/<键>/memory/`

---

## 🧪 自检

运行一次 `python tools/kit_selfcheck.py` 就能检查下面全部项目。钩子在临时主目录中运行，不会动到这台电脑的 `~/.claude`。每次向 GitHub push · PR 时，同样的检查会在 Windows · Linux 上自动运行（`.github/workflows/selfcheck.yml`）。这是模仿四个工具的输入格式来检查钩子，并没有在各应用中实际安装验证。

- **语法 · 配置** — 所有 `.py` 的语法，各工具 4 种配置的 JSON · 钩子文件路径
- **四个工具实际运行** — 用 Claude Code · Codex · Gemini CLI · Grok Build 的输入格式运行注入钩子（Gemini 还检查是否原样返回事件名 `BeforeAgent`），以及空输入 · 损坏的 JSON 是否安静结束
- **会话开始钩子 · 压缩交接** — 角色 · 复盘提醒 · 仓库同步的输出，压缩交接自测
- **记忆系统** — 前置元数据检查（包括能否捕获故意弄坏的 atom）、注入清单 = atom 前置元数据、注入检查（包括不把行尾带注释的待晋升 atom 误报为遗漏，并能捕获不在清单中的 atom）、分数报告、复盘技能衔接、收件箱 → 会话摘要
- **规则报告** — 能否直接读取真实钩子留下的记录来计数、是否排除未到期的规则和用 `related` 关联的规则对、前置元数据检查能否拦住错误日期、记录中的请求文字是否不会泄露到报告里
- **安全钩子 · 待办** — 在临时 git 仓库中跑还原的 18 种场景（应被拦下的和不应被拦下的）、会话开始的一行、台账前置元数据检查
- **文档分层** — 文档检查（包括能否捕获层级倒置的文档）、新建文档 → 通过检查、目录 = 前置元数据、升级（能否拦下空节 · 草稿上层文档 · 未结待办）· 降级（能否拦下跨层替代 · 仍有下层文档时的废弃，替代后下层文档的 parent 是否迁移）
- **团队记忆** — 默认关闭（空的个人项目中不出现团队规则 · 成员提示）、团队 atom 注入（只对相符的请求注入 · 关闭）、会话开始时识别人员（没有线索或有两个匹配时是否询问）、`new_atom --team` → 清单 → 检查、检查工具能否捕获遗漏的团队 atom · 团队 → 个人的 related
- **公开闸门** — 邮箱 · 电话号码 · 个人主目录路径 · 令牌（包括检查器是否真的能捕获的自测）

---

## 📁 文件夹结构

```
personal-harness-kit/
├── CLAUDE.md · AGENTS.md · GEMINI.md   # 常设规则（原文 + 自动副本）
├── SCHEMA.md                           # 前置元数据（YAML frontmatter）结构 — atom · 复盘 · 文档 · 待办
├── .github/workflows/selfcheck.yml     # 每次 push · PR 在 Windows · Linux 上自检
├── .claude/
│   ├── settings.json                   # Claude Code · Grok Build 钩子 · 状态栏
│   ├── hooks/                          # 8 个钩子 + 共用命令解析（_shell.py）+ 2 个自测
│   ├── skills/                         # 9 个技能
│   ├── commands/                       # 6 个命令
│   └── statusline.py
├── .codex/hooks.json                   # OpenAI Codex
├── .gemini/settings.json               # Gemini CLI
├── global-settings.example.json        # 全局安装用示例
├── docs/                               # 分层文档示例（虚构）+ 自动目录 INDEX.md
├── memory/                             # atom · 复盘 · 待办示例（虚构）
├── examples/                           # 案例 · 示例 — 规则生命周期重现（rule-lifecycle/）· 团队记忆示例（team_memory/，默认关闭）
└── tools/                              # 记忆 · 复盘 · 文档 · 待办工具与自检
```

---

## 🆚 与 harness-starter-kit 有什么不同

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hans.md) | **personal-harness-kit** |
|---|---|---|
| 性质 | 作为书的附录制作的最小骨架 | 作者实际使用的驾驭系统的公开版 |
| 钩子 | 2 个（记忆注入 · 复盘提醒） | 8 个（+ 会话角色 · 记忆仓库同步 · 压缩交接 · 待办 · 还原确认 · 团队会话行） |
| 技能 · 命令 | 无 | 9 个技能 · 6 个命令 |
| 记忆工具 | 新建记忆 · 生成清单 | 新建 atom · 前置元数据检查 · 打分 · 晋升闸门 · 会话摘要 · 待办台账 · 关闭交接 |
| 文档 | 无 | 分层文档（L0 ~ L3）· 检查 · 自动目录 · 层级图 |
| 团队记忆 | `team_memory/`（团队 atom 注入 · 共同规则 · 成员个人空间，人员识别靠 CLAUDE.md 指示） | 同一层 + 团队注入清单单独存放 · 检查 · 会话开始钩子识别人员 |
| 如果刚开始 | 从这里开始 | 骨架跑起来后再按需取用 |

---

## 📚 书

| | |
|---|---|
| 📖 **[游戏策划实务即用的 AI · Claude Code 活用法](https://github.com/eremes81/game-design-ai-practice-zh-hans)** | 从零开始搭建这套驾驭系统的记录。1.3（记忆 · 权限 · 设置）· 第 21 部分（自我改进）· 第 24 部分（运营）。GitHub 全文免费 · 7 种语言版本 |
| 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)**（Hanbit Media，2026，韩语） | 面向非开发职场人的书。附录是 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hans.md) |

## 📜 许可

MIT — [`LICENSE`](LICENSE)。可自由使用、修改和分享。

实际客户端规则传递验证（可选）：[步骤与实测结果（英文）](benchmarks/live_client/README.en.md)
