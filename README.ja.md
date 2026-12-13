<div align="center">

# 🧭 パーソナル・ハーネス・キット · Personal Harness Kit

**AI コーディングエージェントが「自分のルールを覚え、自ら良くなっていく」作業環境**

24 年目のゲームプランナーが実際に使っているハーネスから、個人情報と会社の資料だけを取り除いた公開版です。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-D97757)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-ready-412991)
![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-ready-4285F4)
![Grok Build](https://img.shields.io/badge/Grok_Build-ready-000000)

**🌐 言語:** [한국어 — 原文](README.md) · [English](README.en.md) · **日本語** · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

</div>

> [!TIP]
> 📖 **このキットが生まれた本** — [ゲームプランナーのための AI 実務ワークフロー](https://github.com/eremes81/game-design-ai-practice-ja)（GitHub で全文無料 · 7 言語版）
> 🧰 **初めてなら**、いちばん小さな骨組みである [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.ja.md) から始めても構いません。

**ルールはいつ廃止する？** [実際のフックで再現する例](examples/rule-lifecycle/README.ja.md)：データ検査用のルールが用語集の翻訳にも適用された原因と、差し替え後に同じ二つの依頼で何が変わるかを確認できます。

---

## ✨ ひと目でわかる

| | 機能 | 一行説明 |
|:-:|---|---|
| 🧠 | **必要な記憶だけをその時に入れる** | 話しかけるたびに、会話に合うルール · 決定 · フィードバック（atom）を探して AI に先に渡します |
| 🔁 | **振り返りがルールになる循環** | 同じ発見が 3 回以上あれば候補として検討し、実際の作業で役に立ったと確認してから正式なルールに昇格させます |
| 📌 | **会話が圧縮されても途切れない** | 長い会話が圧縮される直前に記録を控え、圧縮後に続けてやることを再び差し込みます |
| 🔒 | **記憶は非公開リポジトリに** | メモリフォルダをセッションの開始 · 終了ごとに非公開 git リポジトリへ自動で送ります |
| 🧭 | **セッションごとに役割を 1 行** | 複数のセッションを同時に立ち上げても、共有ファイルを誰が書くかを決めて互いに上書きしないようにします |
| 🧪 | **自分で検査するキット** | 4 つのツールの実際の入力形式でフックを動かし、わざと壊した入力も捕まえるかを確かめます |

---

## 🤔 なぜ作ったか

AI にルールをどれだけたくさん書いて渡しても、**読まれなければ存在しないルール**です。

著者の実測: ルールファイルが 5 万字を超えると注入の上限（6 千字）で切られ、**後ろの 89% が一度も AI に届いていませんでした**。そこで、ルールを書き足す代わりに、必要なルールだけを必要な瞬間に入れるやり方に変えました。そして、そのルールがどこから来たのか、まだ正しいのかを振り返りで確かめ直します。このキットはその 2 つ、**「適時に入れる」と「振り返りで直す」** をまとめたものです。

---

## 🗺️ 1 日の回り方

```mermaid
flowchart LR
    A([🌅 セッション開始]) --> B[役割 1 行<br/>role_line]
    A --> C[振り返り遅れの通知<br/>retro_check]
    A --> D[メモリリポジトリ同期<br/>hub_git_sync]
    B & C & D --> E{{💬 話しかけるたびに}}
    E --> F[関連 atom の注入<br/>inject_memory]
    F --> G[作業]
    G -->|会話が長くなると| H[圧縮前の記録 · 圧縮後の引き継ぎ<br/>compact_handoff]
    H --> G
    G -->|「セッション終了」| I[session-end<br/>5 段階の締め]
    I --> J[retro<br/>日次振り返り · 昇格候補]
    J --> K([🌙 セッション終了 → リポジトリへ push])
```

---

## 📦 構成要素

### 🪝 フック — 決まったタイミングで自動的に動く仕組み（`.claude/hooks/`）

| フック | いつ | すること | ツール |
|---|---|---|---|
| `inject_memory.py` | 話しかけるたび | 会話に合う atom を探して先に差し込む | 4 つのツールすべて |
| `retro_check.py` | セッション開始 | 最後の振り返りが 7 日を超えて滞っていれば知らせる | 4 つのツールすべて |
| `role_line.py` | セッション開始 | このセッションの役割を 1 行 | 4 つのツールすべて |
| `hub_git_sync.py` | セッション開始 · 終了 | メモリフォルダを非公開リポジトリへ commit · push | 開始 = 4 つのツール · 終了 = Claude Code |
| `compact_handoff.py` | 圧縮の前 · 後、応答 · ツール使用の後 | 圧縮に備えた記録 · 引き継ぎ | Claude Code |

<details>
<summary><b>🧠 inject_memory.py — 必要な記憶だけをその時に入れる</b></summary>

- `memory/_jit_manifest.json` の atom ごとに正規表現（`regex`）と点数（`score`）があります。プロンプトに正規表現が一致する atom を点数順に**最大 3 個**（`max_matches`）選び、本文を **6 千字まで**（`max_atom_body`）会話に付けます。
- 役割別の点数（`scores: {orchestrator, worker}`）を置くと、`MEMORY_INJECT_ROLE` に応じて選び方が変わります。点数が 0 以下の役割では差し込みません。
- 常時ルールは正規表現 `"."` で常に差し込みます。
- 何がいつ注入されたかは `.claude/hooks/_injection_log.txt` に残ります（公開リポジトリには上げません）。
- 入力が空だったり壊れていたりすれば、何もせずに静かに終わります。セッションを止めません。
</details>

<details>
<summary><b>🔁 retro_check.py — 振り返り遅れの通知</b></summary>

- セッションを開くとき、`memory/retro/` の最新の振り返りの日付を見ます。
- 7 日（`STALE_DAYS`）を超えて空いていれば、「振り返りが滞っています」という 1 行をコンテキストに入れます。振り返りはこのハーネスが自ら良くなっていく唯一の通り道なので、途切れたらすぐに知らせます。
</details>

<details>
<summary><b>🧭 role_line.py — セッションの役割</b></summary>

- 起動スクリプトで `CLAUDE_ROLE`（例: `집허브`（ハブ） · `집필`（執筆））を設定してセッションを開くと、最初の行で、そのセッションが何を書いてよいかを 1 行で知らせます。
- 役割表は `memory/rnr.md`（例）にあります。共有索引（MEMORY.md · 注入リスト · 振り返り索引 · グローバルスキル）はハブのセッションだけが書く、というやり方で、同時に立ち上げたセッション同士が上書きしないようにします。
</details>

<details>
<summary><b>🔒 hub_git_sync.py — 非公開メモリリポジトリ</b></summary>

- メモリフォルダが git リポジトリなら、セッションの開始 · 終了ごとに commit → fetch → push します。
- **pull · rebase はしません**。書く場所が 1 つという前提なので、リモートに知らないコミットがあれば push せず、警告だけを出します。
- 同時セッションのロック（10 分）、5 分を過ぎた `index.lock` の自動整理、git 1 回あたり 20 秒の制限、認証ウィンドウの遮断が入っています。
- 結果はセッションの最初の行に `[허브 …] 이번 시작: push 성공 · 미전송 0` のように表示されます。失敗してもセッションは止めません。
</details>

<details>
<summary><b>📌 compact_handoff.py — 圧縮されても途切れない（Claude Code）</b></summary>

- `gate`（応答 · ツール使用の後）: コンテキストが自動圧縮の直前まで埋まると、AI に「先に引き継ぎを書くように」と求めます。
- `snapshot`（圧縮直前）: ユーザー指示の原文 · 直したファイル · コミットを抜き出した要約と、会話記録のコピーを残します。圧縮は止めません。
- `resume`（圧縮後）: 書いておいた引き継ぎを指し示すか、なければ要約をもとに引き継ぎを書かせます。
- 席を外している間に起きる圧縮も `snapshot` + `resume` で埋めます。自己テスト = `.claude/hooks/test_compact_handoff_after_compact.py`。
</details>

### 🧰 スキル — 状況に合わせて AI が従う手順（`.claude/skills/`）

| スキル | こんなとき | すること |
|---|---|---|
| `session-end` | 「セッション終了」 「締め」 「振り返り」 | 5 段階の締め — 日次振り返り → atom 点検 → スキルの自動改善 → 検証 → 引き継ぎ · 索引の整理 |
| `retro` | 「週次振り返り」 「atom 昇格」 | 日次 · 週次 · 月次の振り返りと昇格ゲート（下の 🔁 節） |
| `session-recovery` | 「セッションが切れた」 | 切れたセッションのユーザー発話 · 圧縮要約 · 最後の報告を抜き出し、新しいセッションが引き継ぐ |
| `verify-gate` | AI の結果を報告書に入れる前 | 自己検証 → 決定論的な grep → 人、の三重検証 |
| `honest-prompt` | 作業指示を書くとき | 文脈 · 出力形式 · でっち上げの遮断 · 検証依頼の 4 欄でプロンプトを組み立て · 点検 |
| `decision-track` | 「前にこれ決めたっけ？」 | 決定をカード（id · 責任者 · 根拠）で残し、影響を受ける箇所を逆にたどる |
| `meeting-to-decisions` | 議事録の整理 | 決定 · 責任者 · 根拠 · フォローアップの 4 欄を抽出、責任者が空なら差し戻し |
| `tool-curate` | ツールが増えすぎたとき | バージョン管理の記録で使用度を点数化し、整理候補を選ぶ |
| `verified-handoff-backup` | 外部へバックアップ · 引き継ぎするとき | SHA256 で原本 ↔ バックアップを照合し、古いバックアップを見つけ出す |

### 🛠️ ツール（`tools/`） · コマンド（`.claude/commands/`） · ステータスライン

| ツール | すること |
|---|---|
| `new_atom.py` | 新しい atom をフロントマターのひな形に合わせて作り、`MEMORY.md` の索引に 1 行追加 |
| `build_manifest.py` | atom のフロントマターの `jit:` ブロックから注入リスト（`_jit_manifest.json`）を作り直す · `--check` でずれを確認 |
| `lint_frontmatter.py` | フロントマター検査 — 必須項目 · 許容値 · 名前 = ファイル名 · 正規表現 · `related` リンク · 振り返りのファイル名 |
| `jit_check.py` | 注入リストの点検 — 壊れたパス · 未登録 atom · 正規表現 · 索引漏れ · 本文の長さ · 常時ルールの位置 |
| `atom_autoscore.py` | 振り返りに再登場した回数 · 新しさ · 手動の重み · 新規保護 · 経年減衰で atom の点数を付け直す |
| `extract_session_digest.py` | その日の会話記録と振り返りの受信箱を 1 枚に要約（日次振り返りの材料） |
| `retro_inbox.py` | 会話の外でやったこと · 決定を振り返りの受信箱に 1 行入れる |
| `sync_agent_docs.py` | `CLAUDE.md` → `AGENTS.md` · `GEMINI.md` のコピー同期（+ スキル一覧） |
| `kit_selfcheck.py` | キット全体の自己検査 |

- **コマンド 6 個**: `memory`（メモリの閲覧 · 検索 · 追加） · `memory-optimize`（壊れたリンク · 重複 · 孤立ファイルの診断） · `scan-pii`（個人情報スキャン） · `clean-repo` · `explain` · `sync`（非公開メモリリポジトリの点検）
- **ステータスライン** `.claude/statusline.py`: 右端にコンテキスト使用量のバー（🟩 50% 未満 · 🟨 80% 未満 · 🟥 それ以上）とトークン数を描きます（Claude Code）。

### 🧠 メモリ — atom と振り返り（`memory/`）

```
memory/
├── MEMORY.md               # 索引 — セッションごとに読まれる。1 行のポインタだけ
├── collab_rules.md         # atom: 常時の作業ルール（常に注入）
├── user_preferences.md     # atom: ユーザー情報 · 好み
├── project_sample.md       # atom: 進行中の仕事
├── rnr.md                  # atom: セッション役割表
├── pending-…md             # 昇格待ち atom（注入しない）
├── _jit_manifest.json      # 注入リスト — build_manifest.py が作る
└── retro/
    ├── daily/YYYY-MM-DD.md # 日次振り返り（+ inbox/ 受信箱）
    ├── weekly/YYYY-Www.md  # 週次振り返り
    └── YYYY-MM.md          # 月次振り返り
```

atom 1 つにはルールを 1 つだけ置きます。フロントマターの形は次のとおりです（全体 = [`SCHEMA.md`](SCHEMA.md)）。

```yaml
---
name: project_sample                 # ファイル名と同じ
description: "架空のプロジェクト — 目標 · 決定 · 入口ファイル"
metadata: {node_type: memory, type: project}   # user | feedback | project | reference
status: pending                      # （任意）昇格待ちなら注入しない
jit:                                 # （任意）あれば注入リストに載る
  regex: "사이드 프로젝트|일정 공유"
  score: 70
created: 2026-01-05                  # （任意）点数の計算に使う
---
```

> 例の atom · 振り返りは**すべて架空**で、韓国語で書かれています。消して自分のもので埋めてください。

---

## 🔁 振り返りがルールになる循環

```mermaid
flowchart LR
    A[📝 日次振り返り<br/>「繰り返しの発見」を 1 行] --> B{週次: 同じ発見が<br/>3 回以上あったか？}
    B -- いいえ --> A
    B -- はい --> C[⏳ pending atom<br/>new_atom --pending]
    C --> D[🧪 1〜4 週間運用<br/>役に立ったかを振り返りに記録]
    D --> E{retro promote}
    E -- 昇格 --> F[✅ 正式 atom<br/>jit ブロック · build_manifest]
    E -- 廃棄 --> G[🗑️ 消して理由を 1 行]
    E -- 保留 --> D
    F --> H[🧠 次のセッションから自動注入]
    H --> A
```

- **一度は偶然、二度も偶然かもしれない、三度ならパターン**です。直感をすぐにルールにすると、検証されていないルールが積み重なり、誰もルールを信じなくなります。
- 点数は `atom_autoscore.py` が振り返りを読んで付けます。頻繁に、最近また出てくる atom が上に上がり、長く使われていない atom は下がります。
- 詳しい手順は [`retro` スキル](.claude/skills/retro/SKILL.md) の 4 節にあります。

---

## 🚀 始め方

### 1) フォルダごと開く — 4 つのツール共通

```bash
git clone https://github.com/eremes81/personal-harness-kit
cd personal-harness-kit
python tools/kit_selfcheck.py      # すべての項目が ✅ なら準備完了
```

| ツール | 読む指示ファイル | フック設定 | 最初の 1 回 |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | フォルダを開く |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | フォルダで `codex` → プロジェクトのフックを信頼して承認 |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json`（プロンプトフック名だけ `BeforeAgent`） | フォルダで `gemini` |
| **Grok Build** | `AGENTS.md` | `.claude/settings.json` をそのまま読む | `grok` → `/hooks-trust` |

エージェントに「사이드 프로젝트 일정 공유 도구 어디까지 했지?」と聞いてみてください。例のメモリが韓国語なので、この韓国語の文で試します。フックの出力にサンプルの atom（`project_sample`）が含まれていれば成功です。ほかの atom が先に出ても問題ありません。

> [!NOTE]
> 4 つのツールとも「stdin で JSON を受け取り、stdout JSON の `hookSpecificOutput.additionalContext` をコンテキストに付ける」という同じ規約を使います。だからフックファイルは 1 組で、ツールごとに設定ファイルと指示ファイルの名前だけが違います。Claude Code はスキルを自分で見つけ、ほかのツールは `AGENTS.md` · `GEMINI.md` の末尾のスキル一覧を見て `SKILL.md` を読み、従います。

### 2) 自分のものにする

```bash
# ① 新しい atom を作る → ② 注入リストを更新 → ③ 検査
python tools/new_atom.py feedback report_table_first "보고는 변경 요약 표로 끝낸다" --regex "보고|요약 표"
python tools/build_manifest.py
python tools/lint_frontmatter.py && python tools/jit_check.py

# ルール（CLAUDE.md）を直したらコピーを更新
python tools/sync_agent_docs.py

# 会話の外でやったことを振り返りの受信箱へ
python tools/retro_inbox.py "회의에서 출시일을 3월로 확정"
```

**メモリを非公開で保管するなら**、`memory/` の中で `git init` して**非公開**のリモートを付けてください。`hub_git_sync.py` がセッションの開始 · 終了ごとに送ります。

> [!WARNING]
> 個人メモリをこの公開キットの fork にコミットしないでください。`memory/` は別の非公開リポジトリとして置くことを前提にしています（振り返りの受信箱 `memory/retro/daily/inbox/` は `.gitignore` に入っています）。

### 3) グローバルインストール — どのフォルダでも使う

1. `.claude/hooks/` · `.claude/statusline.py` を `~/.claude/` に、スキル · コマンドを `~/.claude/skills/` · `~/.claude/commands/` にコピーします。
2. `global-settings.example.json` を `~/.claude/settings.json` にマージします。
3. メモリは `~/.claude/projects/<プロジェクトキー>/memory/` に置き、`CLAUDE_MEMORY_PROJECT_KEY` を設定します。プロジェクトキーは、Claude Code を開いたフォルダのパスで英数字 · `-` 以外の文字を `-` に置き換えた名前です（例: `D:\work\my-kit` → `D--work-my-kit`）。

### ⚙️ 環境変数

| 名前 | 意味 | 既定値 |
|---|---|---|
| `HARNESS_MEMORY_DIR` | メモリフォルダを直接指定 | — |
| `CLAUDE_MEMORY_PROJECT_KEY` | グローバルインストール時のメモリフォルダ名 | — |
| `CLAUDE_ROLE` | セッションの役割（`memory/rnr.md`） | 단발（単発） |
| `MEMORY_INJECT_ROLE` | 注入の役割（`worker` · `orchestrator`） | `worker` |
| `HUB_REPO` · `HUB_LABEL` | メモリリポジトリのパス · 最初の行の表示名 | メモリフォルダ |
| `CLAUDE_TRANSCRIPT_DIR` | セッション要約が読む会話記録のフォルダ | 自動検出 |
| `COMPACT_HANDOFF_TEAM_REPO` ほか | チームリポジトリの引き継ぎ規約を使うときだけ | — |

メモリフォルダを探す順番: `HARNESS_MEMORY_DIR` → キット内の `memory/` → 開いたフォルダの `memory/` → `~/.claude/projects/<キー>/memory/`

---

## 🧪 自己検査

`python tools/kit_selfcheck.py` を 1 回実行するだけで、以下をすべて確認します。フックは一時的なホームフォルダで動かすので、この PC の `~/.claude` には触れません。

- **文法 · 設定** — すべての `.py` の文法、ツール別の設定 4 種の JSON · フックファイルのパス
- **4 つのツールの実動作** — Claude Code · Codex · Gemini CLI · Grok Build の入力形式で注入フックを実行（Gemini はイベント名 `BeforeAgent` がそのまま返ってくるかまで）、空の入力 · 壊れた JSON で静かに終わるか
- **セッション開始フック · 圧縮引き継ぎ** — 役割 · 振り返り通知 · リポジトリ同期の出力、圧縮引き継ぎの自己テスト
- **メモリシステム** — フロントマター検査（わざと壊した atom を捕まえるかまで）、注入リスト = atom のフロントマター、注入の点検、点数レポート、振り返りスキルとの連結、受信箱 → セッション要約
- **公開ゲート** — メールアドレス · 電話番号 · 個人のホームパス · トークン（検査器が実際に捕まえるかの自己テストを含む）

---

## 📁 フォルダ構成

```
personal-harness-kit/
├── CLAUDE.md · AGENTS.md · GEMINI.md   # 常時ルール（原本 + 自動コピー）
├── SCHEMA.md                           # フロントマター（YAML frontmatter）の構造
├── .claude/
│   ├── settings.json                   # Claude Code · Grok Build のフック · ステータスライン
│   ├── hooks/                          # フック 5 個 + 圧縮引き継ぎの自己テスト
│   ├── skills/                         # スキル 9 個
│   ├── commands/                       # コマンド 6 個
│   └── statusline.py
├── .codex/hooks.json                   # OpenAI Codex
├── .gemini/settings.json               # Gemini CLI
├── global-settings.example.json        # グローバルインストール用の例
├── memory/                             # atom · 振り返りの例（架空）
└── tools/                              # メモリ · 振り返りのツールと自己検査
```

---

## 🆚 harness-starter-kit と何が違うか

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.ja.md) | **personal-harness-kit** |
|---|---|---|
| 性格 | 本の付録として作った最小の骨組み | 著者が実際に使うハーネスの公開版 |
| フック | 2 個（メモリ注入 · 振り返り通知） | 5 個（+ セッション役割 · メモリリポジトリ同期 · 圧縮引き継ぎ） |
| スキル · コマンド | なし | スキル 9 個 · コマンド 6 個 |
| メモリツール | 新しいメモリ · マニフェスト生成 | atom 作成 · フロントマター検査 · 点数 · 昇格ゲート · セッション要約 |
| 初めてなら | ここから始める | 骨組みが動いてから必要なものだけを持ってくる |

---

## 📚 本

| | |
|---|---|
| 📖 **[ゲームプランナーのための AI 実務ワークフロー](https://github.com/eremes81/game-design-ai-practice-ja)** | このハーネスを一から作っていく記録です。1.3（メモリ · 権限 · 設定） · 第 21 部（自己改善） · 第 24 部（運用）。GitHub で全文無料 · 7 言語版 |
| 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)**（ハンビットメディア、2026、韓国語） | 非開発職の会社員のための本です。付録が [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.ja.md) |

## 📜 ライセンス

MIT — [`LICENSE`](LICENSE)。自由に使い、直し、共有してください。
