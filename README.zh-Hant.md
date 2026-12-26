<div align="center">

# 🧭 個人駕馭套件 · Personal Harness Kit

**只在需要時為 AI 程式設計代理載入相關規則的駕馭套件**

一位從業 24 年的遊戲策劃實際在用的駕馭系統（harness），去掉個人資訊與公司資料後的公開版。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-D97757)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-ready-412991)
![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-ready-4285F4)
![Grok Build](https://img.shields.io/badge/Grok_Build-ready-000000)

**🌐 語言：** [한국어 — 原文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [Tiếng Việt](README.vi.md) · [简体中文](README.zh-Hans.md) · **繁體中文**

</div>

> [!TIP]
> 💛 **如果對你有幫助，歡迎購書支持** — [《AI Workflow for Game Designers》](https://www.amazon.com/dp/B0H421TWBM)（Amazon Kindle 英文版）
>
> 📖 **本套件出自這本書** — [遊戲策劃實務即用的 AI · Claude Code 活用法](https://github.com/eremes81/game-design-ai-practice-zh-hant)（GitHub 全文免費 · 7 種語言版本）
> 🧰 **如果剛開始**，也可以從最小的骨架 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hant.md) 起步。
>
> 🥚 **作者的 YouTube 頻道** — [AI-K-Eggman](https://www.youtube.com/@AI-K-Eggman)（以搞笑方式切入的一種方法）

**什麼時候該停用一條規則？** [用實際的 Hook 重現](examples/rule-lifecycle/README.zh-Hant.md)：檢查匯出資料的規則在翻譯詞彙表時也被觸發，替換後再用同樣的兩個請求驗證結果。

---

## 🚀 5 分鐘入門：驗證第一條規則

此流程假設已安裝 Claude Code。請使用全新複製的目錄，不啟用全域掛鉤或個人記憶。

```bash
git clone https://github.com/eremes81/personal-harness-kit.git
cd personal-harness-kit
python tools/kit_selfcheck.py
```

在同一目錄執行 `claude`，分別在兩個新工作階段送出下列提示。

| Prompt | 預期結果 |
|---|---|
| `사이드 프로젝트 일정 공유 도구 어디까지 했지?` | 包含 `project_sample` |
| `오늘은 테스트만 합니다.` | 不包含 `project_sample`（可以出現 `collab_rules`） |

請查看[掛鉤結果](https://code.claude.com/docs/en/hooks#debug-hooks)的 `additionalContext`，而不是模型的回覆。通過自我檢查不等於實際客戶端已成功注入。

## ✨ 一覽

| | 功能 | 一句話說明 |
|:-:|---|---|
| 🧠 | **只在需要時注入需要的記憶** | 每次輸入時，找出與對話相符的規則 · 決策 · 回饋（atom），先交給 AI |
| 🔁 | **復盤變成規則的循環** | 同一發現出現至少三次，才考慮列為候選；確認它在實際工作中有用後，再晉升為正式規則 |
| 📌 | **對話被壓縮也不中斷** | 長對話被壓縮之前先留下紀錄，壓縮後重新注入接下來要做的事 |
| 🔒 | **記憶放在私有倉庫** | 每次會話開始 · 結束時，自動把記憶資料夾推送到私有 git 倉庫 |
| 🧭 | **每個會話一行角色** | 即使同時開啟多個會話，也事先定好由誰寫入共享檔案，彼此不會互相覆寫 |
| 📚 | **把文件按層級堆疊** | 把策劃 · 設計文件從原則（L0）到實作細節（L3）分成不同的層；層級倒置，或已確認的文件以草稿為依據時，由檢查器抓出 |
| 📋 | **待辦台帳** | 沒做完的事每項一個檔案，每次開啟會話時用一行顯示每個人的數量。沒有依據就無法關閉 |
| 👥 | **團隊共用的記憶（選用）** | 把團隊規則（`team_memory/`）與個人規則一起注入；會話開始時辨識這是誰的會話，並載入此人的協作風格。辨識不了就讓 AI 詢問 |
| 🛡️ | **只擋下無法復原的動作** | 會刪除未提交修改的還原會先列出將被刪除的檔案，並需要確認 |
| 🧪 | **會自我檢查的套件** | 用四個工具的實際輸入格式執行鉤子，並確認連故意弄壞的輸入也能抓到 |

---

## 🤔 為什麼做這個

不管給 AI 寫多少規則，**沒被讀到的規則就等於不存在**。

作者的實測：規則檔超過 5 萬字後，被注入上限（6 千字）截斷，**後面 89% 一次也沒有傳到 AI。** 所以不再多寫規則，而是改成只在需要的時刻注入需要的規則。然後再透過復盤確認那條規則從哪裡來、現在是否仍然正確。本套件就是把這兩件事——**「及時注入」與「靠復盤修正」**——綁在一起的東西。

---

## 🗺️ 一天是怎麼運轉的

```mermaid
flowchart LR
    A([🌅 會話開始]) --> B[一行角色<br/>role_line]
    A --> C[復盤拖延提醒<br/>retro_check]
    A --> D[記憶倉庫同步<br/>hub_git_sync]
    A --> L[一行待辦<br/>open_items_line]
    A --> T[辨識團隊成員 · 協作風格<br/>team_line]
    B & C & D & L & T --> E{{💬 每次輸入時}}
    E --> F[注入相關 atom<br/>inject_memory]
    F --> G[工作]
    G -->|還原| S[還原確認<br/>revert_guard]
    S --> G
    G -->|對話變長時| H[壓縮前紀錄 · 壓縮後交接<br/>compact_handoff]
    H --> G
    G -->|「結束會話」| I[session-end<br/>5 步收尾]
    I --> J[retro<br/>日復盤 · 晉升候選]
    J --> K([🌙 會話結束 → 推送到倉庫])
```

---

## 📦 組成部分

### 🪝 鉤子 — 在固定時機自動執行的裝置（`.claude/hooks/`）

| 鉤子 | 何時 | 作用 | 工具 |
|---|---|---|---|
| `inject_memory.py` | 每次輸入時 | 找出與對話相符的 atom（個人 · 團隊） 並先行注入 | 四個工具皆可 |
| `retro_check.py` | 會話開始 | 上一次復盤拖延超過 7 天時提醒 | 四個工具皆可 |
| `role_line.py` | 會話開始 | 本會話的一行角色 | 四個工具皆可 |
| `hub_git_sync.py` | 會話開始 · 結束 | 把記憶資料夾 commit · push 到私有倉庫 | 開始 = 四個工具 · 結束 = Claude Code |
| `compact_handoff.py` | 壓縮前 · 後，回應 · 工具使用後 | 為壓縮預做的紀錄 · 交接 | Claude Code |
| `open_items_line.py` | 會話開始 | 依人統計待辦台帳中未關閉的項目，用一行提醒 | 四個工具皆可 |
| `team_line.py` | 會話開始 | 有團隊記憶時辨識這是誰的會話，並載入此人的協作風格（不知道就讓 AI 詢問） | 四個工具皆可 |
| `revert_guard.py` | 命令執行前 | 若是會刪除未提交修改的還原（`git restore` · `reset --hard` · `clean -f` · `svn revert` 等），列出將被刪除的檔案並要求確認 | Claude Code |

<details>
<summary><b>🧠 inject_memory.py — 只在需要時注入需要的記憶</b></summary>

- `memory/_jit_manifest.json` 中的每個 atom 都有正規表示式（`regex`）與分數（`score`）。在正規表示式與提示詞相符的 atom 中依分數**最多選 3 個**（`max_matches`），把正文**最多 6 千字**（`max_atom_body`）附加到對話中。
- 若設定了按角色的分數（`scores: {orchestrator, worker}`），會依 `MEMORY_INJECT_ROLE` 做不同的選擇。在分數為 0 以下的角色中不注入。
- 常設規則使用正規表示式 `"."`。`reinject_every` 設為 0 時每次都注入。範例值為 20，同一會話中已注入的 atom 會在 20 次輸入後重新參與選取。空位由得分次高的 atom 補上。壓縮或清空對話後重新計數。
- 每次最多注入 9,000 個字元（`max_total_chars`）。空間不足時，先保留每個 atom 的前 1,000 個字元（`overflow_head_chars`），再依分數順序填滿剩餘空間。截斷的 atom 會附上完整檔案的路徑。只有連開頭也放不下時，才用一行列出名稱、說明與路徑。Claude Code 會[將超過 10,000 個字元的輸出存入檔案，只顯示前 2,000 個字元](https://code.claude.com/docs/en/hooks)。可用 `tools/delivery_audit.py` 統計因此遺漏的規則。
- 背景工作完成通知等自動產生的輸入不會觸發注入（`skip_machine_prompts`）。
- 什麼內容在何時被注入，會留在 `.claude/hooks/_injection_log.txt`（不上傳到公開倉庫）。只記錄規則名稱、時間和字數，**不記錄請求內容**。v0.5.1 及更早版本還會記錄請求的前 80 個字元；若不需要舊記錄，請刪除該檔案。
- 輸入為空或損壞時，什麼也不做，安靜地結束。不會阻擋會話。
</details>

<details>
<summary><b>🔁 retro_check.py — 復盤拖延提醒</b></summary>

- 開啟會話時，查看 `memory/retro/` 中最近一次復盤的日期。
- 若空了超過 7 天（`STALE_DAYS`），就在上下文中放入一行「復盤拖延了」。復盤是這套駕馭系統自我改進的唯一管道，所以一中斷就立刻提醒。
</details>

<details>
<summary><b>🧭 role_line.py — 會話角色</b></summary>

- 在啟動腳本中設定 `CLAUDE_ROLE`（例如 `집허브`（中樞）· `집필`（寫作））後開啟會話，第一行就會用一句話告訴你這個會話可以寫入什麼。
- 角色表在 `memory/rnr.md`（範例）。共享索引（MEMORY.md · 注入清單 · 復盤索引 · 全域技能）只由中樞會話寫入，以此避免同時開啟的會話互相覆寫。
</details>

<details>
<summary><b>🔒 hub_git_sync.py — 私有記憶倉庫</b></summary>

- 若記憶資料夾是 git 倉庫，每次會話開始 · 結束時執行 commit → fetch → push。
- **不執行 pull · rebase。** 前提是只有一處寫入，所以遠端有不認識的提交時不推送，只發出警告。
- 內建同時會話鎖（10 分鐘）、超過 5 分鐘的 `index.lock` 自動清理、單次 git 20 秒上限、阻擋驗證視窗。
- 暫存或提交失敗時停止推送。與遠端一致時顯示無變更，只有遠端分支實際更新後才更新上次推送成功的時間。尚未推送的數量以提交計算。失敗也不會阻擋會話。輸出範例為 `이번 시작: 변경 없음 — 원격과 동일 · 미전송 커밋 0`。
</details>

<details>
<summary><b>📌 compact_handoff.py — 被壓縮也不中斷（Claude Code）</b></summary>

- `gate`（回應 · 工具使用後）：上下文快滿到自動壓縮的邊緣時，要求 AI「先寫交接」。
- `snapshot`（壓縮前一刻）：留下擷取使用者指令原文 · 修改過的檔案 · 提交的摘要，以及對話紀錄副本。不阻擋壓縮。
- `resume`（壓縮後）：指向已寫好的交接；若沒有，就讓 AI 依摘要撰寫交接。
- 離開座位期間發生的壓縮，也用 `snapshot` + `resume` 補上。自我測試 = `.claude/hooks/test_compact_handoff_after_compact.py`。
- 用完的交接以 `tools/handoff_close.py` 連同依據一起關閉（見下方 📋 節）。
</details>

<details>
<summary><b>🛡️ revert_guard.py — 只擋下無法復原的動作（Claude Code）</b></summary>

- 本套件不從上面附加規則，而是靠復盤讓規則長出來。不過**無法復原的動作**是例外，由機器擋下。
- `revert_guard`：只有在還原命令的對象中**確實有**未提交的修改時才詢問。沒有要刪除的東西時什麼也不輸出。會列出每個檔案的狀態 · 最後修改時間 · 大小，方便確認其中是否混有其他會話或其他人的修改。無法事先解析對象時（變數 · 命令替換）會詢問；若是無人值守執行（`HARNESS_UNATTENDED=1`）則擋下。
- 它不把 heredoc 本文 · 引號內的文字（提交訊息等）當作命令；判定因例外而中斷時，在 stderr 留一行後放行（以免壞掉的鉤子擋住所有命令）。共用的命令解析 = `_shell.py`。
</details>

### 🧰 技能 — AI 依情境遵循的流程（`.claude/skills/`）

| 技能 | 何時用 | 作用 |
|---|---|---|
| `session-end` | 「結束會話」 「收尾」 「復盤」 | 5 步收尾 — 日復盤 → atom 檢查 → 技能自動改進 → 驗證 → 交接 · 索引整理 |
| `retro` | 「週復盤」 「atom 晉升」 | 日 · 週 · 月復盤與晉升關卡（下方 🔁 節） |
| `session-recovery` | 「會話斷了」 | 擷取中斷會話的使用者發言 · 壓縮摘要 · 最後報告，讓新會話接手 |
| `verify-gate` | 把 AI 結果放進報告之前 | 自我驗證 → 確定性 grep → 人工，三重驗證 |
| `honest-prompt` | 撰寫工作指令時 | 用脈絡 · 輸出格式 · 阻止編造 · 要求驗證 4 格組裝並檢查提示詞 |
| `decision-track` | 「之前是不是定過這個？」 | 把決策留成卡片（id · 負責人 · 依據），並回溯受影響的地方 |
| `meeting-to-decisions` | 整理會議紀錄 | 擷取決策 · 負責人 · 依據 · 後續四欄，負責人空白則退回 |
| `tool-curate` | 工具變得太多時 | 用版本控制紀錄為使用程度評分，挑出整理候選 |
| `verified-handoff-backup` | 對外備份 · 交接時 | 用 SHA256 比對原始檔 ↔ 備份，揪出過時的備份 |

### 🛠️ 工具（`tools/`）· 命令（`.claude/commands/`）· 狀態列

| 工具 | 作用 |
|---|---|
| `new_atom.py` | 依前置中繼資料範本新建 atom，並在 `MEMORY.md` 索引中加一行 · 加 `--team` 則建在團隊記憶中 |
| `build_manifest.py` | 依 atom 前置中繼資料的 `jit:` 區塊重建注入清單（`_jit_manifest.json`）· 用 `--check` 確認是否不一致 |
| `lint_frontmatter.py` | 前置中繼資料檢查 — 必填欄位 · 允許值 · 名稱 = 檔名 · 正規表示式 · `related` 連結 · 復盤檔名 |
| `jit_check.py` | 注入清單檢查 — 損壞路徑 · 未登錄 atom · 正規表示式 · 索引遺漏 · 正文長度 · 常設規則位置 · 單次注入量（上限 10,000 個字元）· 會比對到其他單字片段的短條件 |
| `atom_autoscore.py` | 依在復盤中再次出現的次數 · 新近程度 · 手動權重 · 新項保護 · 老化衰減，重新為 atom 評分 |
| `rule_report.py` | 報告每條規則的注入次數 · 注入的文字量 · 從未注入的規則 · 已到複查日期（`review_after`）的規則 · 衝突候選（唯讀） |
| `delivery_audit.py` | 從會話記錄統計被替換為預覽的次數、各 atom 的送達率及會話啟動掛鉤的逾時次數（唯讀，僅輸出名稱和統計數字） |
| `extract_session_digest.py` | 把當天的對話紀錄與復盤收件匣彙成一頁摘要（日復盤素材） |
| `retro_inbox.py` | 把對話之外做的事 · 決策往復盤收件匣加一行 |
| `sync_agent_docs.py` | 同步 `CLAUDE.md` → `AGENTS.md` · `GEMINI.md` 副本（+ 技能清單） |
| `new_doc.py` | 以前置中繼資料範本與依層劃分的節（第一節 = 「의도」（意圖））新建分層文件 |
| `lint_docs.py` | 文件檢查 — 必填欄位 · 允許值 · 層級倒置（parent 不是更上層）· 參照不存在的文件 · 以草稿為依據的提醒 |
| `doc_index.py` | 依前置中繼資料重建 `docs/INDEX.md` 的分層目錄與層級圖（Mermaid）· `--check` |
| `doc_status.py` | 文件升級（草稿 → 已確認）· 降級（→ 已被取代 · 已廢棄）— 先檢查關卡（上層文件 · 依據已確認 · 無空節 · 無未結待辦 · 同一層），再遷移下層文件的 parent · refs 並重建目錄 · 預設只預覽 |
| `open_items.py` | 待辦台帳 — 新增 · 等待 · 附依據關閉 · 清單 · 檢查 · 會話開始的一行 |
| `handoff_close.py` | 確認依據欄位後，把用完的交接文件移到 `_completed/` |
| `kit_selfcheck.py` | 整個套件的自我檢查 |

- **6 個命令**：`memory`（檢視 · 搜尋 · 新增記憶）· `memory-optimize`（診斷損壞連結 · 重複 · 孤立檔案）· `scan-pii`（個人資訊掃描）· `clean-repo` · `explain` · `sync`（檢查私有記憶倉庫）
- **狀態列** `.claude/statusline.py`：在最右端畫出上下文用量條（🟩 未滿 50% · 🟨 未滿 80% · 🟥 以上）與 token 數（Claude Code）。

### 🧠 記憶 — atom 與復盤（`memory/`）

```
memory/
├── MEMORY.md               # 索引 — 每個會話都會讀取。只放一行指標
├── collab_rules.md         # atom：常設工作規則（始終注入）
├── user_preferences.md     # atom：使用者資訊 · 偏好
├── project_sample.md       # atom：進行中的工作
├── rnr.md                  # atom：會話角色表
├── pending-…md             # 待晉升 atom（不注入）
├── _jit_manifest.json      # 注入清單 — 由 build_manifest.py 產生
├── open_items/             # 待辦台帳 — 每項一個檔案
└── retro/
    ├── daily/YYYY-MM-DD.md # 日復盤（+ inbox/ 收件匣）
    ├── weekly/YYYY-Www.md  # 週復盤
    └── YYYY-MM.md          # 月復盤
```

一個 atom 只放一條規則。前置中繼資料的格式如下（完整說明 = [`SCHEMA.md`](SCHEMA.md)）。

```yaml
---
name: project_sample                 # 與檔名相同
description: "虛構專案 — 目標 · 決策 · 入口檔案"
metadata: {node_type: memory, type: project}   # user | feedback | project | reference
status: pending                      # （選填）待晉升時不注入
jit:                                 # （選填）有此區塊就會列入注入清單
  regex: "사이드 프로젝트|일정 공유"
  score: 70
created: 2026-01-05                  # （選填）用於計算分數
---
```

> 範例 atom · 復盤**全部是虛構的**，並以韓語撰寫。刪掉後換成你自己的內容即可。

### 📚 文件分層（`docs/`）

把策劃 · 設計文件按層級堆疊。下層文件出自緊鄰的上一層文件（`parent`）。四個範例是依虛構的「業餘專案 A」寫成的。

| 層 | 寫什麼 | 範例 |
|---|---|---|
| `L0` | 不變的原則 · 不做的事 | `L0_vision.md` |
| `L1` | 基本規則 · 公式 · 數值 | `L1_rules.md` |
| `L2` | 單一系統的規格 | `L2_calendar.md` |
| `L3` | 單一畫面 · 功能的實作細節 | `L3_weekly_view.md`（草稿） |
| `meta` | 文件管理用 | — |

```yaml
---
name: L2_calendar        # 與檔名相同
title: "日曆畫面規格"
layer: L2                # L0 | L1 | L2 | L3 | meta
status: confirmed        # draft | confirmed | superseded | deprecated
updated: 2026-01-05
parent: L1_rules         # 必須是更上層的文件 — 倒置時檢查器會擋下
refs: [L0_vision]        # 依據文件 — 已確認的文件以草稿為依據時會提醒
---
```

- `new_doc.py` 產生範本，`lint_docs.py` 檢查，`doc_index.py` 重寫 [`docs/INDEX.md`](docs/INDEX.md)（分層目錄 + 層級圖）。狀態不手改，用 `doc_status.py` 升級（草稿 → 已確認：僅當上層文件 · 依據已確認且沒有空節 · 未結待辦時）與降級（→ 已被取代 · 已廢棄：把下層文件的 parent · refs 遷到替代文件）。完整說明 = [`SCHEMA.md`](SCHEMA.md) §6。
- 一談到文件，就會注入 atom `doc_layer_rules`，讓 AI 也依同樣的規則撰寫文件。

### 📋 待辦台帳（`memory/open_items/`）· 關閉交接

- 會話內沒做完的事，不寫在交接 · 復盤的末尾，而是作為一個檔案放進台帳。在前置中繼資料中寫明負責解決的人（`me` · `ai` · `check` · `other:<誰>`）、狀態（`open` · `waiting` · `done` · `dropped`）、等待的條件（`until`）與關閉的依據（`resolved_by`）。
- 開啟會話時會出現一行 `[남은 일] 열린 3: AI 몫 1 · 내 판단 1 · 직접 확인 1 · 먼저 볼 것 = …`。帶優先標記（`priority: high`）的項目排在依從舊到新排序的項目之前。
- 用完的交接文件寫上 `status: resolved | registered | closed | superseded` 與依據欄位，再以 `tools/handoff_close.py <交接> --apply` 關閉。若是 `registered`，所指向的台帳項目必須真的存在才能關閉。完整說明 = [`SCHEMA.md`](SCHEMA.md) §7。

### 👥 團隊記憶（`team_memory/`，選用）

- 只有多人使用同一套 harness 時才開啟。把 `team_memory/` 放進專案倉庫，大家一起拉取。個人 `memory/` 仍歸各自所有。最早來自 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) 中的同名資料夾，本工具包補上了工具這一側（注入 · 檢查 · 會話開始行）。**預設為關閉。**把工具包的範例（`examples/team_memory/`）複製到專案根目錄作為 `team_memory/`，並依團隊改掉虛構成員與範例規則後即可開啟。
- **團隊 atom（`atoms/`）** 與個人 atom 使用相同的前置中繼資料。注入鉤子同時讀取個人與團隊的注入清單，團隊 atom 帶 `[팀]`（團隊）標記注入。新建團隊 atom 用 `python tools/new_atom.py … --team`（範圍 團隊 · 分數 60），清單由 `build_manifest.py` 分別為個人與團隊產生。
- **會話開始行（`team_line`）** 用 `users.md` 辨識這是誰的會話，並載入此人的 `context.md`。沒有線索或有兩個以上符合時，不去猜測而是讓 AI 詢問。在每台電腦上設定 `HARNESS_TEAM_MEMBER` 最可靠。
- **共同規則（`shared/`）** 不注入，需要時再讀。`shared/` · `atoms/` 只在復盤達成共識後才修改，其他成員的資料夾只讀。把個人規則升為團隊規則，走復盤技能晉升關卡的第 7 步。完整說明 = [`SCHEMA.md`](SCHEMA.md) §8 · [`examples/team_memory/README.md`](examples/team_memory/README.md)。

---

## 🔁 復盤變成規則的循環

```mermaid
flowchart LR
    A[📝 日復盤<br/>一行「反覆出現的發現」] --> B{週復盤：同一發現是否<br/>出現至少三次？}
    B -- 否 --> A
    B -- 是 --> C[⏳ pending atom<br/>new_atom --pending]
    C --> D[🧪 試運行 1~4 週<br/>在復盤中記錄是否有用]
    D --> E{retro promote}
    E -- 晉升 --> F[✅ 正式 atom<br/>jit 區塊 · build_manifest]
    E -- 廢棄 --> G[🗑️ 刪除並寫一行理由]
    E -- 暫緩 --> D
    F --> H[🧠 從下一個會話起自動注入]
    H --> A
```

- **一次是偶然，兩次也許還是偶然，三次就是模式**。如果把直覺直接變成規則，未經驗證的規則就會越積越多，最後誰都不再相信規則。
- 分數由 `atom_autoscore.py` 讀取復盤後評定。經常且最近再次出現的 atom 會往上升，長期沒用到的 atom 會往下降。
- 詳細步驟見 [`retro` 技能](.claude/skills/retro/SKILL.md) 第 4 節。

---

## 🚀 開始使用

### 1) 開啟整個資料夾 — 四個工具通用

```bash
git clone https://github.com/eremes81/personal-harness-kit
cd personal-harness-kit
python tools/kit_selfcheck.py      # 所有項目都是 ✅ 就準備好了
```

| 工具 | 讀取的指令檔 | 鉤子設定 | 首次一次 |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | 開啟資料夾 |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | 在資料夾中執行 `codex` → 同意信任專案鉤子 |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json`（僅提示詞鉤子名為 `BeforeAgent`） | 在資料夾中執行 `gemini` |
| **Grok Build** | `AGENTS.md` | 直接讀取 `.claude/settings.json` | `grok` → `/hooks-trust` |

向代理提問「사이드 프로젝트 일정 공유 도구 어디까지 했지?」。範例記憶是韓語，所以用這句韓語來測試。Hook 輸出包含範例 atom（`project_sample`）即表示通過，其他 atom 可以排在前面。

> [!NOTE]
> 四個工具都使用同一約定：「從 stdin 接收 JSON，並把 stdout JSON 中的 `hookSpecificOutput.additionalContext` 附加到上下文」。因此鉤子檔案只有一套，各工具只是設定檔與指令檔的名稱不同。Claude Code 會自己找到技能，其他工具則查看 `AGENTS.md` · `GEMINI.md` 末尾的技能清單，讀取 `SKILL.md` 並依其執行。

**實驗功能（選用）：** [根據規則描述選擇 ID，再依所選 ID 取得正文](README.en.md#experimental-rule-catalog)（英文說明）。預設不啟用。

### 2) 變成你自己的

```bash
# ① 新建 atom → ② 更新注入清單 → ③ 檢查
python tools/new_atom.py feedback report_table_first "보고는 변경 요약 표로 끝낸다" --regex "보고|요약 표"
python tools/build_manifest.py
python tools/lint_frontmatter.py && python tools/jit_check.py

# 修改規則（CLAUDE.md）後更新副本
python tools/sync_agent_docs.py

# 把對話之外做的事放進復盤收件匣
python tools/retro_inbox.py "회의에서 출시일을 3월로 확정"

# 文件：新建文件 → 檢查 → 目錄 →（填好各節後）升級 · 降級
python tools/new_doc.py L2 reminder "알림 사양" --parent L1_rules
python tools/lint_docs.py && python tools/doc_index.py
python tools/doc_status.py promote L2_reminder --apply
python tools/doc_status.py retire L2_calendar --by L2_calendar_v2 --apply

# 待辦：新增 → 關閉
python tools/open_items.py add backup-script "주 1회 백업 스크립트를 만든다" --owner ai
python tools/open_items.py close backup-script --by "커밋 abc1234"

# 團隊使用時：新建團隊 atom（復盤達成共識後）→ 更新清單
cp -r examples/team_memory team_memory   # 開啟（首次一次）— 然後改掉虛構成員 · 範例規則
python tools/new_atom.py feedback team_review_before_merge "합치기 전 한 명이 읽는다" --regex "합치|병합" --team
python tools/build_manifest.py
```

> 範例文件（`docs/`）與範例待辦（`memory/open_items/`）也是虛構的。刪掉後，會話開始的那一行 · 目錄也會一起清空（執行一次 `python tools/doc_index.py`）。範例團隊記憶（`examples/team_memory/`）也是虛構的，預設關閉。

**若要私下保存記憶**，在 `memory/` 中執行 `git init` 並加入**私有**遠端。`hub_git_sync.py` 會在每次會話開始 · 結束時推送。

> [!WARNING]
> 不要把個人記憶提交到這個公開套件的 fork。`memory/` 的前提是另外作為私有倉庫保存（復盤收件匣 `memory/retro/daily/inbox/` 已列入 `.gitignore`）。

### 3) 全域安裝 — 在任何資料夾中使用

1. 把 `.claude/hooks/` · `.claude/statusline.py` 複製到 `~/.claude/`，把技能 · 命令複製到 `~/.claude/skills/` · `~/.claude/commands/`。
2. 把 `global-settings.example.json` 合併進 `~/.claude/settings.json`。
3. 文件 · 待辦 · 關閉交接的工具在套件資料夾的 `tools/` 中執行（鉤子不靠這些工具也能運作）。若要讓關閉交接的提示指向套件工具，就在 `COMPACT_HANDOFF_CLOSE_SCRIPT` 中填入 `<套件資料夾>/tools/handoff_close.py`。
4. 記憶放在 `~/.claude/projects/<專案鍵>/memory/`，並設定 `CLAUDE_MEMORY_PROJECT_KEY`。專案鍵是把開啟 Claude Code 的資料夾路徑中英數字 · `-` 以外的字元換成 `-` 後的名稱（例如 `D:\work\my-kit` → `D--work-my-kit`）。

### ⚙️ 環境變數

| 名稱 | 意義 | 預設 |
|---|---|---|
| `HARNESS_MEMORY_DIR` | 直接指定記憶資料夾 | — |
| `CLAUDE_MEMORY_PROJECT_KEY` | 全域安裝時的記憶資料夾名稱 | — |
| `CLAUDE_ROLE` | 會話角色（`memory/rnr.md`） | 단발（單次） |
| `MEMORY_INJECT_ROLE` | 注入角色（`worker` · `orchestrator`） | `worker` |
| `HARNESS_INJECTION_LOG` | `off` 表示不保留注入記錄 | 保留（不含請求內容） |
| `HUB_REPO` · `HUB_LABEL` | 記憶倉庫路徑 · 第一行顯示名稱 | 記憶資料夾 |
| `CLAUDE_TRANSCRIPT_DIR` | 會話摘要要讀取的對話紀錄資料夾 | 自動搜尋 |
| `HARNESS_DOCS_DIR` | 直接指定文件資料夾 | 開啟的資料夾 → 套件的 `docs/` |
| `HARNESS_HANDOFF_DIR` | `handoff_close.py` 依名稱尋找交接的資料夾 | `~/.claude/personal/handoffs/` |
| `HARNESS_TEAM_DIR` | 直接指定團隊記憶資料夾（`off` 為關閉） | 開啟的資料夾中的 `team_memory/`（沒有則關閉） |
| `HARNESS_TEAM_MEMBER` | 這台電腦的團隊成員名稱（`team_memory/<名稱>/`）— 會話開始行最先查看 | `users.md` 中的工作資料夾線索 |
| `HARNESS_GUARD_ASK_OFF` | 不詢問直接放行的確認鉤子名稱（逗號分隔，例如 `revert_guard`） | — |
| `HARNESS_UNATTENDED` | 為 `1` 時表示無人值守執行 — 在需要確認處擋下 | — |
| `COMPACT_HANDOFF_TEAM_REPO` 等 | 僅在使用團隊倉庫交接約定時（`COMPACT_HANDOFF_CLOSE_SCRIPT` = 關閉交接的工具，預設 = 套件的 `tools/handoff_close.py`） | — |

尋找記憶資料夾的順序：`HARNESS_MEMORY_DIR` → 套件內 `memory/` → 開啟的資料夾中的 `memory/` → `~/.claude/projects/<鍵>/memory/`

---

## 🧪 自我檢查

執行一次 `python tools/kit_selfcheck.py` 就會檢查下列全部項目。鉤子在臨時家目錄中執行，不會動到這台電腦的 `~/.claude`。每次向 GitHub push · PR 時，同樣的檢查會在 Windows · Linux 上自動執行（`.github/workflows/selfcheck.yml`）。這是模仿四個工具的輸入格式來檢查鉤子，並沒有在各應用中實際安裝驗證。

- **語法 · 設定** — 所有 `.py` 的語法，各工具 4 種設定檔的 JSON · 鉤子檔案路徑
- **四個工具的實際運作** — 以 Claude Code · Codex · Gemini CLI · Grok Build 的輸入格式執行注入鉤子（Gemini 還會確認事件名稱 `BeforeAgent` 是否原樣傳回），以及空輸入 · 損壞的 JSON 是否安靜結束
- **會話開始鉤子 · 壓縮交接** — 角色 · 復盤提醒 · 倉庫同步的輸出，壓縮交接的自我測試
- **記憶系統** — 前置中繼資料檢查（包括能否抓到故意弄壞的 atom）、注入清單 = atom 前置中繼資料、注入檢查（包括不把行尾帶註解的待晉升 atom 誤報為遺漏，並能抓到不在清單中的 atom）、分數報告、復盤技能連結、收件匣 → 會話摘要
- **規則報告** — 能否直接讀取真實鉤子留下的記錄來計數、是否排除未到期的規則和用 `related` 關聯的規則對、前置中繼資料檢查能否擋下錯誤日期、記錄中的請求文字是否不會洩漏到報告裡
- **安全鉤子 · 待辦** — 在臨時 git 倉庫中跑還原的 18 種情境（應被擋下的與不應被擋下的）、會話開始的一行、台帳前置中繼資料檢查
- **文件分層** — 文件檢查（包括能否抓到層級倒置的文件）、新建文件 → 通過檢查、目錄 = 前置中繼資料、升級（能否擋下空節 · 草稿上層文件 · 未結待辦）· 降級（能否擋下跨層替代 · 仍有下層文件時的廢棄，替代後下層文件的 parent 是否遷移）
- **團隊記憶** — 預設關閉（空的個人專案中不出現團隊規則 · 成員提示）、團隊 atom 注入（只對相符的請求注入 · 關閉）、會話開始時辨識人員（沒有線索或有兩個符合時是否詢問）、`new_atom --team` → 清單 → 檢查、檢查工具能否抓到遺漏的團隊 atom · 團隊 → 個人的 related
- **公開關卡** — 電子郵件 · 電話號碼 · 個人家目錄路徑 · token（包括確認檢查器真的能抓到的自我測試）

---

## 📁 資料夾結構

```
personal-harness-kit/
├── CLAUDE.md · AGENTS.md · GEMINI.md   # 常設規則（原版 + 自動副本）
├── SCHEMA.md                           # 前置中繼資料（YAML frontmatter）結構 — atom · 復盤 · 文件 · 待辦
├── .github/workflows/selfcheck.yml     # 每次 push · PR 在 Windows · Linux 上自我檢查
├── .claude/
│   ├── settings.json                   # Claude Code · Grok Build 鉤子 · 狀態列
│   ├── hooks/                          # 8 個鉤子 + 共用命令解析（_shell.py）+ 2 個自我測試
│   ├── skills/                         # 9 個技能
│   ├── commands/                       # 6 個命令
│   └── statusline.py
├── .codex/hooks.json                   # OpenAI Codex
├── .gemini/settings.json               # Gemini CLI
├── global-settings.example.json        # 全域安裝用範例
├── docs/                               # 分層文件範例（虛構）+ 自動目錄 INDEX.md
├── memory/                             # atom · 復盤 · 待辦範例（虛構）
├── examples/                           # 案例 · 範例 — 規則生命週期重現（rule-lifecycle/）· 團隊記憶範例（team_memory/，預設關閉）
└── tools/                              # 記憶 · 復盤 · 文件 · 待辦工具與自我檢查
```

---

## 🆚 與 harness-starter-kit 有何不同

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hant.md) | **personal-harness-kit** |
|---|---|---|
| 性質 | 作為書的附錄製作的最小骨架 | 作者實際使用的駕馭系統的公開版 |
| 鉤子 | 2 個（記憶注入 · 復盤提醒） | 8 個（+ 會話角色 · 記憶倉庫同步 · 壓縮交接 · 待辦 · 還原確認 · 團隊會話行） |
| 技能 · 命令 | 無 | 9 個技能 · 6 個命令 |
| 記憶工具 | 新建記憶 · 產生注入清單 | 新建 atom · 前置中繼資料檢查 · 評分 · 晉升關卡 · 會話摘要 · 待辦台帳 · 關閉交接 |
| 文件 | 無 | 分層文件（L0 ~ L3）· 檢查 · 自動目錄 · 層級圖 |
| 團隊記憶 | `team_memory/`（團隊 atom 注入 · 共同規則 · 成員個人空間，人員辨識靠 CLAUDE.md 指示） | 同一層 + 團隊注入清單分開存放 · 檢查 · 會話開始鉤子辨識人員 |
| 如果剛開始 | 從這裡開始 | 骨架跑起來後再按需取用 |

---

## 📚 書

| | |
|---|---|
| 📖 **[遊戲策劃實務即用的 AI · Claude Code 活用法](https://github.com/eremes81/game-design-ai-practice-zh-hant)** | 從零打造這套駕馭系統的紀錄。1.3（記憶 · 權限 · 設定）· 第 21 部分（自我改進）· 第 24 部分（營運）。GitHub 全文免費 · 7 種語言版本 |
| 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)**（Hanbit Media，2026，韓語） | 給非開發職場人的書。附錄是 [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.zh-Hant.md) |

## 📜 授權

MIT — [`LICENSE`](LICENSE)。可自由使用、修改和分享。

實際用戶端規則傳遞驗證（選用）：[步驟與實測結果（英文）](benchmarks/live_client/README.en.md)
