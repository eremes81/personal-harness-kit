# 個人駕馭套件 (Personal Harness Kit)

**🌐 語言：** [한국어 — 原文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [简体中文](README.zh-Hans.md) · **繁體中文**

📖 本套件出自這本書 → **[遊戲策劃實務即用的 AI · Claude Code 活用法](https://github.com/eremes81/game-design-ai-practice-zh-hant)**（GitHub 全文免費）

> 一位從業 24 年的遊戲策劃實際在用的 AI 程式設計代理個人駕馭系統（harness），去掉個人資訊與公司資料後的公開版。
> 每次對話時先注入相關規則，復盤拖延時提醒，對話被壓縮時留下交接，並把記憶自動推送到私有倉庫。
> 同一個資料夾可直接在 **Claude Code · OpenAI Codex · Gemini CLI · Grok Build** 中執行。

---

## 0. 這是什麼套件

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hant.md) | **personal-harness-kit**（本倉庫） |
|---|---|---|
| 性質 | 作為書的附錄製作的最小骨架 | 作者實際使用的駕馭系統的公開版 |
| 鉤子 | 2 個（記憶注入 · 復盤提醒） | 5 個（+ 會話角色 · 記憶倉庫同步 · 壓縮交接） |
| 技能 | 無 | 9 個（含復盤 · atom 晉升） |
| 如果剛開始 | 從那裡開始 | 骨架跑起來後再按需取用 |

## 1. 內容

**鉤子**（`.claude/hooks/`）

| 檔案 | 何時 | 作用 |
|---|---|---|
| `inject_memory.py` | 每次輸入 | 用 `memory/_jit_manifest.json` 中的正規表示式找出與目前對話相符的記憶（atom）並先行注入 |
| `retro_check.py` | 會話開始 | 上一次復盤拖延時提醒 |
| `role_line.py` | 會話開始 | 注入一行本會話的角色（中樞 · 寫作 · 單次）→ `memory/rnr.md` |
| `hub_git_sync.py` | 會話開始 · 結束 | 把記憶資料夾 commit · push 到**私有** git 倉庫。遠端領先時不推送並發出警告 |
| `compact_handoff.py` | 壓縮前後 · 工具使用後 | 壓縮前保存紀錄，壓縮後重新注入要接續的內容（僅 Claude Code） |

**技能**（`.claude/skills/`）

| 技能 | 作用 |
|---|---|
| `session-end` | 會話收尾 5 步 — 復盤 · 記憶檢查 · 技能改進 · 驗證 · 交接 |
| `retro` | 日 · 週 · 月復盤；反覆出現的發現 → 待晉升 atom → 衡量 → 正式 atom |
| `session-recovery` | 新會話接手中斷的會話 |
| `verify-gate` | AI 輸出進入決策、資料或報告前的三重驗證 |
| `honest-prompt` | 檢查工作指令提示詞 |
| `decision-track` | 把決策記成卡片（id · 負責人 · 依據） |
| `meeting-to-decisions` | 從會議紀錄中擷取決策 |
| `tool-curate` | 稽核不再使用的工具和腳本 |
| `verified-handoff-backup` | 經過驗證的備份與交接 |

**規則 · 記憶範本 · 工具**

- `CLAUDE.md` — 常設工作規則。作者實際使用的規則，只刪去了事件描述。`AGENTS.md` · `GEMINI.md` 是自動副本。
- `memory/` — 索引（`MEMORY.md`）、3 個範例 atom、1 個待晉升（pending）範例、會話角色表（`rnr.md`）、注入清單（`_jit_manifest.json`）、復盤範本。**全部是虛構範例（韓語）。**
- `tools/kit_selfcheck.py` — 按四個工具的約定實際執行鉤子的自我檢查。
- `tools/jit_check.py` — 檢查注入清單。
- `tools/sync_agent_docs.py` — 同步指令檔副本。
- `SCHEMA.md` — atom · 復盤 · 注入清單的前置中繼資料（YAML frontmatter）結構與允許值。
- `tools/new_atom.py` — 新建 atom（含前置中繼資料與索引中的一行）。
- `tools/build_manifest.py` — 依 atom 前置中繼資料的 `jit:` 區塊重建注入清單。
- `tools/lint_frontmatter.py` — 前置中繼資料檢查（必填欄位 · 允許值 · 名稱 · 正規表示式 · 連結 · 復盤檔名）。
- `tools/atom_autoscore.py` — 依 atom 在復盤中再次出現的次數與新近程度重新評分。
- `tools/extract_session_digest.py` · `tools/retro_inbox.py` — 把當天對話紀錄與復盤收件匣彙成一頁 · 往收件匣加一行（復盤素材）。
- `.claude/commands/` — 6 個命令：`memory` · `memory-optimize` · `scan-pii` · `clean-repo` · `explain` · `sync`（檢查私有記憶倉庫）。
- `.claude/statusline.py` — 狀態列（上下文用量條，Claude Code）。

## 2. 用法（開啟整個資料夾）

1. Python 3.8 以上、git。
2. 複製本倉庫，在該資料夾中啟動代理。

| 工具 | 讀取的指令檔 | 鉤子設定 | 首次一次 |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | 開啟資料夾 |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | 在資料夾中執行 `codex` → 同意信任專案鉤子 |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json`（僅提示詞鉤子名為 `BeforeAgent`） | 在資料夾中執行 `gemini` |
| **Grok Build** | `AGENTS.md` | 直接讀取 `.claude/settings.json` | `grok` → `/hooks-trust` |

3. 確認：
   - 執行 `python tools/kit_selfcheck.py`，看所有項是否都是 ✅。
   - 向代理提問「사이드 프로젝트 일정 공유 도구 어디까지 했지?」。範例記憶是韓語，請用這句韓語測試。如果範例記憶先出現，就代表成功了。

- 四個工具的鉤子使用同一約定：從 stdin 接收 JSON，並把 stdout JSON 中的 `hookSpecificOutput.additionalContext` 附加到上下文。因此鉤子檔案只有一套，各工具只是設定檔與指令檔名不同。
- Claude Code 會自己找到技能。其他工具讀取 `AGENTS.md` · `GEMINI.md` 末尾的技能清單，再依 `SKILL.md` 執行。
- `compact_handoff.py` 依賴 Claude Code 的壓縮事件與對話紀錄格式，所以只在 Claude Code 中註冊。在其他工具中它會安靜地結束。

## 3. 變成你自己的

1. 刪除 `memory/` 中的範例，把自己的規則、決策、回饋各寫成一個 atom。用 `python tools/new_atom.py <type> <name> "<一行>" --regex "<條件>"` 新建 atom，再依 `python tools/build_manifest.py` → `python tools/lint_frontmatter.py` → `python tools/jit_check.py` 的順序更新與檢查。前置中繼資料結構見 `SCHEMA.md`，復盤與晉升步驟見 `retro` 技能。
2. 把 `CLAUDE.md` 改成自己的規則後，執行 `python tools/sync_agent_docs.py`。
3. 若要私下保存記憶，在 `memory/` 中 `git init` 並加入**私有**遠端，`hub_git_sync.py` 會在每次會話開始與結束時推送。⚠ 不要把個人記憶提交到這個公開套件的 fork。
4. 若要使用會話角色，在啟動腳本中設定 `CLAUDE_ROLE`（例如 `집허브` = 中樞）。角色表在 `memory/rnr.md`。

**全域安裝**（在任何資料夾中使用）

- 把鉤子複製到 `~/.claude/hooks/`，並把 `global-settings.example.json` 合併進 `~/.claude/settings.json`。
- 記憶放在 `~/.claude/projects/<專案鍵>/memory/`，並把該資料夾名填入 `CLAUDE_MEMORY_PROJECT_KEY`。其他位置用 `HARNESS_MEMORY_DIR`。
- 尋找記憶資料夾的順序：`HARNESS_MEMORY_DIR` → 套件內 `memory/` → 開啟的資料夾中的 `memory/` → `~/.claude/projects/<鍵>/memory/`

## 4. 書

- 📖 **[遊戲策劃實務即用的 AI · Claude Code 活用法](https://github.com/eremes81/game-design-ai-practice-zh-hant)** — 從零打造這套駕馭系統的紀錄（1.3 記憶 · 權限 · 設定，第 21 部分 自我改進，第 24 部分 營運）。GitHub 全文免費 · 7 種語言版本。
- 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)**（Hanbit Media，2026，韓語）— 給非開發職場人的書，附錄是 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hant.md)。

## 5. 授權

MIT — 見 `LICENSE`。可自由使用、修改和分享。
