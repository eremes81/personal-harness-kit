<div align="center">

# 🧭 パーソナル・ハーネス・キット · Personal Harness Kit

**AI コーディングエージェントに、必要なルールだけを必要なときに読み込ませるハーネス**

24 年目のゲームプランナーが実際に使っているハーネスから、個人情報と会社の資料だけを取り除いた公開版です。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-D97757)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-ready-412991)
![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-ready-4285F4)
![Grok Build](https://img.shields.io/badge/Grok_Build-ready-000000)

**🌐 言語:** [한국어 — 原文](README.md) · [English](README.en.md) · **日本語** · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [Tiếng Việt](README.vi.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

</div>

> [!TIP]
> 💛 **役に立ったら、本の購入で応援してください** — [『ゲームプランナーのための AI 実務ワークフロー』](https://www.amazon.co.jp/dp/B0GZ33SGMK)（Amazon Kindle、日本語版）
>
> 📖 **このキットが生まれた本** — [ゲームプランナーのための AI 実務ワークフロー](https://github.com/eremes81/game-design-ai-practice-ja)（GitHub で全文無料 · 7 言語版）
> 🧰 **初めてなら**、いちばん小さな骨組みである [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.ja.md) から始めても構いません。
>
> 🥚 **著者の YouTube チャンネル** — [AI-K-Eggman](https://www.youtube.com/@AI-K-Eggman)（コミカルにアプローチするための方法）

**ルールはいつ廃止する？** [実際のフックで再現する例](examples/rule-lifecycle/README.ja.md)：データ検査用のルールが用語集の翻訳にも適用された原因と、差し替え後に同じ二つの依頼で何が変わるかを確認できます。

---

## 🚀 5 分で始める：最初のルールを確認

Claude Code がインストール済みであることが前提です。初回はグローバル設定や個人メモリを使わず、新しいクローンで試します。

```bash
git clone https://github.com/eremes81/personal-harness-kit.git
cd personal-harness-kit
python tools/kit_selfcheck.py
```

同じフォルダで `claude` を起動し、それぞれ別の新規セッションで入力します。

| Prompt | 期待結果 |
|---|---|
| `사이드 프로젝트 일정 공유 도구 어디까지 했지?` | `project_sample` あり |
| `오늘은 테스트만 합니다.` | `project_sample` なし（`collab_rules` は表示されても正常） |

モデルの返答ではなく、[フック結果](https://code.claude.com/docs/en/hooks#debug-hooks)の `additionalContext` を確認します。自己診断の合格は実際の注入を保証しません。

## ✨ ひと目でわかる

| | 機能 | 一行説明 |
|:-:|---|---|
| 🧠 | **必要な記憶だけをその時に入れる** | 話しかけるたびに、会話に合うルール · 決定 · フィードバック（atom）を探して AI に先に渡します |
| 🔁 | **振り返りがルールになる循環** | 同じ発見が 3 回以上あれば候補として検討し、実際の作業で役に立ったと確認してから正式なルールに昇格させます |
| 📌 | **会話が圧縮されても途切れない** | 長い会話が圧縮される直前に記録を控え、圧縮後に続けてやることを再び差し込みます |
| 🔒 | **記憶は非公開リポジトリに** | メモリフォルダをセッションの開始 · 終了ごとに非公開 git リポジトリへ自動で送ります |
| 🧭 | **セッションごとに役割を 1 行** | 複数のセッションを同時に立ち上げても、共有ファイルを誰が書くかを決めて互いに上書きしないようにします |
| 📚 | **文書を階層で積み上げる** | 企画 · 設計の文書を原則（L0）から実装の詳細（L3）までレイヤーに分け、階層が逆転したり確定文書が草案を根拠にしたりすると検査器が捕まえます |
| 📋 | **残作業台帳** | 終わらなかった仕事を項目 1 つにつきファイル 1 つで置き、セッションを開くたびに人ごとの件数を 1 行で示します。根拠なしには閉じられません |
| 👥 | **チームで共有するメモリ（任意）** | チームのルール（`team_memory/`）を個人のルールと一緒に注入し、セッションを開くと誰のセッションかを特定して、その人の協業スタイルを入れます。分からなければ尋ねさせます |
| 🛡️ | **取り消せない動作だけを止める** | コミットしていない修正を消す巻き戻しは、消えるファイルを見せて確認を取ります |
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
    A --> L[残作業を 1 行<br/>open_items_line]
    A --> T[チームメンバー特定 · 協業スタイル<br/>team_line]
    B & C & D & L & T --> E{{💬 話しかけるたびに}}
    E --> F[関連 atom の注入<br/>inject_memory]
    F --> G[作業]
    G -->|巻き戻し| S[巻き戻しの確認<br/>revert_guard]
    S --> G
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
| `inject_memory.py` | 話しかけるたび | 会話に合う atom（個人 · チーム）を探して先に差し込む | 4 つのツールすべて |
| `retro_check.py` | セッション開始 | 最後の振り返りが 7 日を超えて滞っていれば知らせる | 4 つのツールすべて |
| `role_line.py` | セッション開始 | このセッションの役割を 1 行 | 4 つのツールすべて |
| `hub_git_sync.py` | セッション開始 · 終了 | メモリフォルダを非公開リポジトリへ commit · push | 開始 = 4 つのツール · 終了 = Claude Code |
| `compact_handoff.py` | 圧縮の前 · 後、応答 · ツール使用の後 | 圧縮に備えた記録 · 引き継ぎ | Claude Code |
| `open_items_line.py` | セッション開始 | 残作業台帳の開いている項目を人ごとに数えて 1 行で知らせる | 4 つのツールすべて |
| `team_line.py` | セッション開始 | チームメモリがあれば誰のセッションかを特定し、その人の協業スタイルを入れる（分からなければ尋ねさせる） | 4 つのツールすべて |
| `revert_guard.py` | コマンド実行前 | コミットしていない修正を消す巻き戻し（`git restore` · `reset --hard` · `clean -f` · `svn revert` など）なら、消えるファイルを見せて確認を取る | Claude Code |

<details>
<summary><b>🧠 inject_memory.py — 必要な記憶だけをその時に入れる</b></summary>

- `memory/_jit_manifest.json` の atom ごとに正規表現（`regex`）と点数（`score`）があります。プロンプトに正規表現が一致する atom を点数順に**最大 3 個**（`max_matches`）選び、本文を **6 千字まで**（`max_atom_body`）会話に付けます。
- 役割別の点数（`scores: {orchestrator, worker}`）を置くと、`MEMORY_INJECT_ROLE` に応じて選び方が変わります。点数が 0 以下の役割では差し込みません。
- 常時ルールの正規表現は `"."` です。`reinject_every` が 0 なら毎回、例の 20 なら同じセッションで一度入れた atom は 20 回目の入力で再び候補になります。空いた枠には次点の atom が入り、会話を圧縮またはクリアすると履歴がリセットされます。
- 1 回の上限は 9,000 文字（`max_total_chars`）です。収まらない場合は各 atom の先頭 1,000 文字（`overflow_head_chars`）を優先し、残りをスコア順に埋めます。途中で切れた atom には全文のパスを添え、先頭も入らない場合だけ名前・説明・パスを 1 行で示します。Claude Code は[10,000 文字を超える出力をファイルに保存し、先頭 2,000 文字だけを表示します](https://code.claude.com/docs/en/hooks)。`tools/delivery_audit.py` でこの損失を集計できます。
- バックグラウンド処理の完了通知など、自動生成された入力には注入しません（`skip_machine_prompts`）。
- 何がいつ注入されたかは `.claude/hooks/_injection_log.txt` に残ります（公開リポジトリには上げません）。記録するのはルール名・時刻・文字数だけで、**依頼文は記録しません**。v0.5.1 以前は依頼文の先頭 80 文字も記録していたので、古い記録が不要ならこのファイルを削除してください。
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
- ステージングやコミットに失敗すると push を中止します。リモートと同じなら変更なしと表示し、リモートのブランチを更新したときだけ最終成功時刻を更新します。未送信の単位はコミットです。失敗してもセッションは続きます。表示例は `이번 시작: 변경 없음 — 원격과 동일 · 미전송 커밋 0` です。
</details>

<details>
<summary><b>📌 compact_handoff.py — 圧縮されても途切れない（Claude Code）</b></summary>

- `gate`（応答 · ツール使用の後）: コンテキストが自動圧縮の直前まで埋まると、AI に「先に引き継ぎを書くように」と求めます。
- `snapshot`（圧縮直前）: ユーザー指示の原文 · 直したファイル · コミットを抜き出した要約と、会話記録のコピーを残します。圧縮は止めません。
- `resume`（圧縮後）: 書いておいた引き継ぎを指し示すか、なければ要約をもとに引き継ぎを書かせます。
- 席を外している間に起きる圧縮も `snapshot` + `resume` で埋めます。自己テスト = `.claude/hooks/test_compact_handoff_after_compact.py`。
- 使い終わった引き継ぎは `tools/handoff_close.py` で根拠とともに閉じます（下の 📋 節）。
</details>

<details>
<summary><b>🛡️ revert_guard.py — 取り消せない動作だけを止める（Claude Code）</b></summary>

- このキットはルールを上から付け足さず、振り返りで育てる側です。ただし**取り消せない動作**は例外として機械が止めます。
- `revert_guard`: 巻き戻しコマンドの対象にコミットしていない修正が**あるときだけ**尋ねます。消すものがなければ何も出しません。ファイルごとに状態 · 最終更新時刻 · サイズを見せるので、ほかのセッションや人の修正が混ざっていないかを確かめられます。対象を前もって解決できなければ（変数 · コマンド置換）尋ね、無人実行（`HARNESS_UNATTENDED=1`）なら止めます。
- heredoc の本文 · 引用符の中の文字（コミットメッセージなど）はコマンドとして見ず、判定が例外で落ちたら stderr に 1 行残して通します（壊れたフックがすべてのコマンドを止めないように）。共通のコマンド解析 = `_shell.py`。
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
| `new_atom.py` | 新しい atom をフロントマターのひな形に合わせて作り、`MEMORY.md` の索引に 1 行追加 · `--team` ならチームメモリに |
| `build_manifest.py` | atom のフロントマターの `jit:` ブロックから注入リスト（`_jit_manifest.json`）を作り直す · `--check` でずれを確認 |
| `lint_frontmatter.py` | フロントマター検査 — 必須項目 · 許容値 · 名前 = ファイル名 · 正規表現 · `related` リンク · 振り返りのファイル名 |
| `jit_check.py` | 注入リストの点検 — 壊れたパス · 未登録 atom · 正規表現 · 索引漏れ · 本文の長さ · 常時ルールの位置 · 1 回の注入量（上限 10,000 文字）・単語の一部にも一致する短い条件 |
| `atom_autoscore.py` | 振り返りに再登場した回数 · 新しさ · 手動の重み · 新規保護 · 経年減衰で atom の点数を付け直す |
| `rule_report.py` | ルールごとの注入回数 · 注入した文字量 · 一度も注入されていないルール · 見直し日（`review_after`）が来たルール · 衝突候補を報告（読み取り専用） |
| `delivery_audit.py` | セッション記録からプレビューへの置換回数、atom ごとの到達率、開始時のフックのタイムアウトを集計します（読み取り専用、名前と件数のみ） |
| `extract_session_digest.py` | その日の会話記録と振り返りの受信箱を 1 枚に要約（日次振り返りの材料） |
| `retro_inbox.py` | 会話の外でやったこと · 決定を振り返りの受信箱に 1 行入れる |
| `sync_agent_docs.py` | `CLAUDE.md` → `AGENTS.md` · `GEMINI.md` のコピー同期（+ スキル一覧） |
| `new_doc.py` | レイヤー文書をフロントマターのひな形とレイヤー別の節（最初の節 = 「의도」（意図））で作る |
| `lint_docs.py` | 文書検査 — 必須項目 · 許容値 · 階層の逆転（parent がより上のレイヤーではない） · 存在しない文書への参照 · 草案を根拠にしたときの通知 |
| `doc_index.py` | `docs/INDEX.md` のレイヤー別目次と階層図（Mermaid）をフロントマターから作り直す · `--check` |
| `doc_status.py` | 文書を上げる（草案 → 確定）· 下ろす（→ 置き換え済み · 廃止）— 関門（上位文書 · 根拠が確定 · 空の節なし · 開いた残作業なし · 同じレイヤー）を確かめてから、下位文書の parent · refs を移し目次を作り直す · 既定はプレビュー |
| `open_items.py` | 残作業台帳 — 追加 · 待機 · 根拠を付けて閉じる · 一覧 · 検査 · セッション開始の 1 行 |
| `handoff_close.py` | 使い終わった引き継ぎ文書を、根拠の項目を確かめてから `_completed/` へ移す |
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
├── open_items/             # 残作業台帳 — 項目 1 つにファイル 1 つ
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

### 📚 文書レイヤー（`docs/`）

企画 · 設計の文書を階層で積み上げます。下のレイヤーの文書は、すぐ上のレイヤーの文書（`parent`）から出てきます。例の 4 枚は、架空の「サイドプロジェクト A」に沿って書いたものです。

| レイヤー | 何を書くか | 例 |
|---|---|---|
| `L0` | 変わらない原則 · やらないこと | `L0_vision.md` |
| `L1` | 基本ルール · 公式 · 値 | `L1_rules.md` |
| `L2` | システム 1 つの仕様 | `L2_calendar.md` |
| `L3` | 画面 · 機能 1 つの実装の詳細 | `L3_weekly_view.md`（草案） |
| `meta` | 文書管理用 | — |

```yaml
---
name: L2_calendar        # ファイル名と同じ
title: "カレンダー画面の仕様"
layer: L2                # L0 | L1 | L2 | L3 | meta
status: confirmed        # draft | confirmed | superseded | deprecated
updated: 2026-01-05
parent: L1_rules         # より上のレイヤーの文書でなければならない — 逆なら検査器が止める
refs: [L0_vision]        # 根拠文書 — 確定文書が草案を根拠にすると知らせる
---
```

- `new_doc.py` がひな形を作り、`lint_docs.py` が検査し、`doc_index.py` が [`docs/INDEX.md`](docs/INDEX.md)（レイヤー別目次 + 階層図）を書き直します。状態は手で書き換えず、`doc_status.py` で上げ（草案 → 確定：上位文書 · 根拠が確定で、空の節 · 開いた残作業がないときだけ）、下ろします（→ 置き換え済み · 廃止：下位文書の parent · refs を代わりの文書へ移す）。全体 = [`SCHEMA.md`](SCHEMA.md) §6。
- 文書の話が出ると atom `doc_layer_rules` が注入され、AI も同じルールで文書を書きます。

### 📋 残作業台帳（`memory/open_items/`） · 引き継ぎを閉じる

- セッション内に終わらなかった仕事は、引き継ぎ · 振り返りの末尾に書かず、台帳にファイル 1 つとして入れます。解決する人（`me` · `ai` · `check` · `other:<誰>`）、状態（`open` · `waiting` · `done` · `dropped`）、待っている条件（`until`）、閉じる根拠（`resolved_by`）をフロントマターに置きます。
- セッションを開くと `[남은 일] 열린 3: AI 몫 1 · 내 판단 1 · 직접 확인 1 · 먼저 볼 것 = …` という 1 行が載ります。優先の印（`priority: high`）が古い順より前に立ちます。
- 使い終わった引き継ぎ文書は `status: resolved | registered | closed | superseded` と根拠の項目を書き、`tools/handoff_close.py <引き継ぎ> --apply` で閉じます。`registered` なら、指し示した台帳の項目が実際にあるときだけ閉じられます。全体 = [`SCHEMA.md`](SCHEMA.md) §7。

### 👥 チームメモリ（`team_memory/`、任意）

- 複数の人が同じハーネスを使うときだけオンにします。プロジェクトのリポジトリに `team_memory/` を置き、全員で取得します。個人の `memory/` はそのまま各自のものです。最初に作ったのは [harness-starter-kit](https://github.com/eremes81/harness-starter-kit) の同名フォルダで、このキットはツール側（注入 · 検査 · セッション開始の行）を加えました。**既定ではオフです。**キットの例（`examples/team_memory/`）をプロジェクトのルートに `team_memory/` としてコピーし、架空のメンバーと例のルールをチームに合わせて書き換えるとオンになります。
- **チーム atom（`atoms/`）** は個人 atom と同じフロントマターです。注入フックが個人 · チームの注入リストを一緒に読み、`[팀]`（チーム）の印を付けて入れます。新しいチーム atom は `python tools/new_atom.py … --team`（範囲 チーム · 点数 60）、リストは `build_manifest.py` が個人 · チームそれぞれ作ります。
- **セッション開始の行（`team_line`）** が `users.md` で誰のセッションかを特定し、その人の `context.md` を入れます。手がかりがない、または 2 つ以上合うときは推測せず尋ねさせます。PC ごとに `HARNESS_TEAM_MEMBER` を置くのがいちばん確実です。
- **共通ルール（`shared/`）** は注入せず、必要なときに読みます。`shared/` · `atoms/` は振り返りで合意した後にだけ直し、他のメンバーのフォルダは読むだけにします。個人のルールをチームに上げる道は、振り返りスキルの昇格ゲート 7 番です。全体 = [`SCHEMA.md`](SCHEMA.md) §8 · [`examples/team_memory/README.md`](examples/team_memory/README.md)。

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

**実験機能（任意）：** [規則の説明から ID を選択し、指定した本文だけを取得する](README.en.md#experimental-rule-catalog) 方法を英語版に記載しています。既定では有効になりません。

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

# 文書: 新しい文書 → 検査 → 目次 → （節を埋めたあと）上げる · 下ろす
python tools/new_doc.py L2 reminder "알림 사양" --parent L1_rules
python tools/lint_docs.py && python tools/doc_index.py
python tools/doc_status.py promote L2_reminder --apply
python tools/doc_status.py retire L2_calendar --by L2_calendar_v2 --apply

# 残作業: 追加 → 閉じる
python tools/open_items.py add backup-script "주 1회 백업 스크립트를 만든다" --owner ai
python tools/open_items.py close backup-script --by "커밋 abc1234"

# チームで使うとき：チーム atom を作る（振り返りで合意した後）→ リスト更新
cp -r examples/team_memory team_memory   # オンにする（最初に 1 回）— 架空のメンバー · 例のルールは書き換える
python tools/new_atom.py feedback team_review_before_merge "합치기 전 한 명이 읽는다" --regex "합치|병합" --team
python tools/build_manifest.py
```

> 例の文書（`docs/`）と例の残作業（`memory/open_items/`）も架空です。消すとセッション開始の行 · 目次も一緒に空になります（`python tools/doc_index.py` を 1 回実行します）。例のチームメモリ（`examples/team_memory/`）も架空で、既定ではオフです。

**メモリを非公開で保管するなら**、`memory/` の中で `git init` して**非公開**のリモートを付けてください。`hub_git_sync.py` がセッションの開始 · 終了ごとに送ります。

> [!WARNING]
> 個人メモリをこの公開キットの fork にコミットしないでください。`memory/` は別の非公開リポジトリとして置くことを前提にしています（振り返りの受信箱 `memory/retro/daily/inbox/` は `.gitignore` に入っています）。

### 3) グローバルインストール — どのフォルダでも使う

1. `.claude/hooks/` · `.claude/statusline.py` を `~/.claude/` に、スキル · コマンドを `~/.claude/skills/` · `~/.claude/commands/` にコピーします。
2. `global-settings.example.json` を `~/.claude/settings.json` にマージします。
3. 文書 · 残作業 · 引き継ぎを閉じるツールは、キットフォルダの `tools/` から実行します（フックはツールがなくても動きます）。引き継ぎを閉じる案内がキットのツールを指すようにするには、`COMPACT_HANDOFF_CLOSE_SCRIPT` に `<キットフォルダ>/tools/handoff_close.py` を設定します。
4. メモリは `~/.claude/projects/<プロジェクトキー>/memory/` に置き、`CLAUDE_MEMORY_PROJECT_KEY` を設定します。プロジェクトキーは、Claude Code を開いたフォルダのパスで英数字 · `-` 以外の文字を `-` に置き換えた名前です（例: `D:\work\my-kit` → `D--work-my-kit`）。

### ⚙️ 環境変数

| 名前 | 意味 | 既定値 |
|---|---|---|
| `HARNESS_MEMORY_DIR` | メモリフォルダを直接指定 | — |
| `CLAUDE_MEMORY_PROJECT_KEY` | グローバルインストール時のメモリフォルダ名 | — |
| `CLAUDE_ROLE` | セッションの役割（`memory/rnr.md`） | 단발（単発） |
| `MEMORY_INJECT_ROLE` | 注入の役割（`worker` · `orchestrator`） | `worker` |
| `HARNESS_INJECTION_LOG` | `off` なら注入の記録を残さない | 残す（依頼文は除く） |
| `HUB_REPO` · `HUB_LABEL` | メモリリポジトリのパス · 最初の行の表示名 | メモリフォルダ |
| `CLAUDE_TRANSCRIPT_DIR` | セッション要約が読む会話記録のフォルダ | 自動検出 |
| `HARNESS_DOCS_DIR` | 文書フォルダを直接指定 | 開いたフォルダ → キットの `docs/` |
| `HARNESS_HANDOFF_DIR` | `handoff_close.py` が名前で引き継ぎを探すフォルダ | `~/.claude/personal/handoffs/` |
| `HARNESS_TEAM_DIR` | チームメモリのフォルダを直接指定（`off` でオフ） | 開いたフォルダの `team_memory/`（なければオフ） |
| `HARNESS_TEAM_MEMBER` | この PC のチームメンバー名（`team_memory/<名前>/`）— セッション開始の行が最初に見る | `users.md` の作業フォルダの手がかり |
| `HARNESS_GUARD_ASK_OFF` | 尋ねずに通す確認フックの名前（カンマ区切り、例: `revert_guard`） | — |
| `HARNESS_UNATTENDED` | `1` なら無人実行 — 確認の場面で止める | — |
| `COMPACT_HANDOFF_TEAM_REPO` ほか | チームリポジトリの引き継ぎ規約を使うときだけ（`COMPACT_HANDOFF_CLOSE_SCRIPT` = 引き継ぎを閉じるツール、既定 = キットの `tools/handoff_close.py`） | — |

メモリフォルダを探す順番: `HARNESS_MEMORY_DIR` → キット内の `memory/` → 開いたフォルダの `memory/` → `~/.claude/projects/<キー>/memory/`

---

## 🧪 自己検査

`python tools/kit_selfcheck.py` を 1 回実行するだけで、以下をすべて確認します。フックは一時的なホームフォルダで動かすので、この PC の `~/.claude` には触れません。GitHub への push · PR のたびに、同じ検査が Windows · Linux で自動的に動きます（`.github/workflows/selfcheck.yml`）。4 つのツールの入力形式をまねてフックを検査したもので、各アプリに実際にインストールして確認したものではありません。

- **文法 · 設定** — すべての `.py` の文法、ツール別の設定 4 種の JSON · フックファイルのパス
- **4 つのツールの実動作** — Claude Code · Codex · Gemini CLI · Grok Build の入力形式で注入フックを実行（Gemini はイベント名 `BeforeAgent` がそのまま返ってくるかまで）、空の入力 · 壊れた JSON で静かに終わるか
- **セッション開始フック · 圧縮引き継ぎ** — 役割 · 振り返り通知 · リポジトリ同期の出力、圧縮引き継ぎの自己テスト
- **メモリシステム** — フロントマター検査（わざと壊した atom を捕まえるかまで）、注入リスト = atom のフロントマター、注入の点検（行末にコメントが付いた昇格待ち atom を漏れと誤検出しないか、リストにない atom を捕まえるかまで）、点数レポート、振り返りスキルとの連結、受信箱 → セッション要約
- **ルール報告** — 実際のフックが残した記録をそのまま読んで数えるか、期日前のルールと `related` で結んだ組を除くか、不正な日付をフロントマター検査が止めるか、記録内の依頼文が報告に漏れないか
- **安全フック · 残作業** — 一時的な git リポジトリで巻き戻しのシナリオ 18 通り（引っかかるべきものと引っかかってはいけないもの）、セッション開始の 1 行、台帳のフロントマター検査
- **文書レイヤー** — 文書検査（階層が逆転した文書を捕まえるかまで）、新しい文書 → 検査通過、目次 = フロントマター、上げる（空の節 · 草案の上位文書 · 開いた残作業を止めるか）· 下ろす（別レイヤーでの置き換え · 下位文書が残る廃止を止めるか、置き換えると下位文書の parent が移るか）
- **チームメモリ** — 既定でオフ（空の個人プロジェクトでチームのルール · メンバーの文言が出ないか）、チーム atom の注入（合う依頼にだけ入るか · オフ）、セッション開始時の人物特定（手がかりがない · 2 つ合うときは尋ねるか）、`new_atom --team` → リスト → 点検、点検ツールが漏れたチーム atom · チーム → 個人の related を捕まえるか
- **公開ゲート** — メールアドレス · 電話番号 · 個人のホームパス · トークン（検査器が実際に捕まえるかの自己テストを含む）

---

## 📁 フォルダ構成

```
personal-harness-kit/
├── CLAUDE.md · AGENTS.md · GEMINI.md   # 常時ルール（原本 + 自動コピー）
├── SCHEMA.md                           # フロントマター（YAML frontmatter）の構造 — atom · 振り返り · 文書 · 残作業
├── .github/workflows/selfcheck.yml     # push · PR ごとに Windows · Linux で自己検査
├── .claude/
│   ├── settings.json                   # Claude Code · Grok Build のフック · ステータスライン
│   ├── hooks/                          # フック 8 個 + 共通のコマンド解析（_shell.py） + 自己テスト 2 個
│   ├── skills/                         # スキル 9 個
│   ├── commands/                       # コマンド 6 個
│   └── statusline.py
├── .codex/hooks.json                   # OpenAI Codex
├── .gemini/settings.json               # Gemini CLI
├── global-settings.example.json        # グローバルインストール用の例
├── docs/                               # レイヤー文書の例（架空） + 自動目次 INDEX.md
├── memory/                             # atom · 振り返り · 残作業の例（架空）
├── examples/                           # 事例 · 例 — ルールのライフサイクル再現（rule-lifecycle/） · チームメモリの例（team_memory/、既定でオフ）
└── tools/                              # メモリ · 振り返り · 文書 · 残作業のツールと自己検査
```

---

## 🆚 harness-starter-kit と何が違うか

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.ja.md) | **personal-harness-kit** |
|---|---|---|
| 性格 | 本の付録として作った最小の骨組み | 著者が実際に使うハーネスの公開版 |
| フック | 2 個（メモリ注入 · 振り返り通知） | 8 個（+ セッション役割 · メモリリポジトリ同期 · 圧縮引き継ぎ · 残作業 · 巻き戻しの確認 · チームのセッション行） |
| スキル · コマンド | なし | スキル 9 個 · コマンド 6 個 |
| メモリツール | 新しいメモリ · マニフェスト生成 | atom 作成 · フロントマター検査 · 点数 · 昇格ゲート · セッション要約 · 残作業台帳 · 引き継ぎを閉じる |
| 文書 | なし | レイヤー文書（L0 〜 L3） · 検査 · 自動目次 · 階層図 |
| チームメモリ | `team_memory/`（チーム atom の注入 · 共通ルール · メンバーごとの空間、人物特定は CLAUDE.md の指示） | 同じ層 + チームの注入リストを分ける · 点検 · セッション開始フックが人物を特定 |
| 初めてなら | ここから始める | 骨組みが動いてから必要なものだけを持ってくる |

---

## 📚 本

| | |
|---|---|
| 📖 **[ゲームプランナーのための AI 実務ワークフロー](https://github.com/eremes81/game-design-ai-practice-ja)** | このハーネスを一から作っていく記録です。1.3（メモリ · 権限 · 設定） · 第 21 部（自己改善） · 第 24 部（運用）。GitHub で全文無料 · 7 言語版 |
| 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)**（ハンビットメディア、2026、韓国語） | 非開発職の会社員のための本です。付録が [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.ja.md) |

## 📜 ライセンス

MIT — [`LICENSE`](LICENSE)。自由に使い、直し、共有してください。

実際のクライアントでのルール配信検証（任意）: [手順と実測結果（英語）](benchmarks/live_client/README.en.md)
