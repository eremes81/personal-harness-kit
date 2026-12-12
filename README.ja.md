# パーソナル・ハーネス・キット (Personal Harness Kit)

**🌐 言語:** [한국어 — 原文](README.md) · [English](README.en.md) · **日本語** · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

📖 このキットが生まれた本 → **[ゲームプランナーのための AI 実務ワークフロー](https://github.com/eremes81/game-design-ai-practice-ja)**（GitHub で全文無料）

> ゲーム業界 24 年目のプランナーが実際に使っている AI コーディングエージェントの個人ハーネスから、個人情報と会社の資料を取り除いた公開版です。
> 話しかけるたびに関連ルールを先に差し込み、振り返りが滞れば知らせ、会話が圧縮されるときは引き継ぎを残し、メモリを非公開リポジトリへ自動で送ります。
> **Claude Code · OpenAI Codex · Gemini CLI · Grok Build** で同じフォルダがそのまま動きます。

---

## 0. どんなキットか

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.ja.md) | **personal-harness-kit**（このリポジトリ） |
|---|---|---|
| 性格 | 本の付録として作った最小の骨組み | 著者が実際に使うハーネスの公開版 |
| フック | 2 個（メモリ注入 · 振り返り通知） | 5 個（+ セッション役割 · メモリリポジトリ同期 · 圧縮引き継ぎ） |
| スキル | なし | 9 個（振り返り · atom 昇格を含む） |
| 初めてなら | ここから | 骨組みが動いてから必要なものだけ |

## 1. 中身

**フック**（`.claude/hooks/`）

| ファイル | いつ | すること |
|---|---|---|
| `inject_memory.py` | 話しかけるたび | `memory/_jit_manifest.json` の正規表現で今の会話に合うメモリ（atom）を探し、先に差し込む |
| `retro_check.py` | セッション開始 | 最後の振り返りが滞っていれば知らせる |
| `role_line.py` | セッション開始 | このセッションの役割（ハブ · 執筆 · 単発）を 1 行入れる → `memory/rnr.md` |
| `hub_git_sync.py` | セッション開始 · 終了 | メモリフォルダを**非公開** git リポジトリへ commit · push。リモートが先行していれば push せず警告 |
| `compact_handoff.py` | 圧縮の前後 · ツール使用後 | 圧縮前に記録を控え、圧縮後に引き継ぐ内容を再注入（Claude Code 専用） |

**スキル**（`.claude/skills/`）

| スキル | すること |
|---|---|
| `session-end` | セッション締めの 5 段階 — 振り返り · メモリ点検 · スキル改善 · 検証 · 引き継ぎ |
| `retro` | 日次 · 週次 · 月次の振り返り、繰り返しの発見 → 昇格待ち atom → 計測 → 正式 atom |
| `session-recovery` | 切れたセッションを新しいセッションが引き継ぐ |
| `verify-gate` | AI の出力を決定 · データ · 報告に入れる前の三重検証 |
| `honest-prompt` | 作業指示プロンプトの点検 |
| `decision-track` | 決定をカード（id · 責任者 · 根拠）で残す |
| `meeting-to-decisions` | 議事録から決定を抜き出す |
| `tool-curate` | 使っていないツール · スクリプトの監査 |
| `verified-handoff-backup` | 検証済みのバックアップ · 引き継ぎ |

**ルール · メモリのひな形 · ツール**

- `CLAUDE.md` — 常時の作業ルール。著者が実際に使うルールから出来事の描写だけを除いた。`AGENTS.md` · `GEMINI.md` は自動コピー。
- `memory/` — 索引（`MEMORY.md`）、例の atom 3 個、昇格待ちの例 1 個、セッション役割表（`rnr.md`）、注入リスト（`_jit_manifest.json`）、振り返りのひな形。**すべて架空の例（韓国語）**。
- `tools/kit_selfcheck.py` — 4 つのツールの規約でフックを実際に動かす自己検査。
- `tools/jit_check.py` — 注入リストの点検。
- `tools/sync_agent_docs.py` — 指示ファイルのコピー同期。
- `SCHEMA.md` — atom · 振り返り · 注入リストのフロントマター（YAML）構造と許容値。
- `tools/new_atom.py` — 新しい atom を作る（フロントマター · 索引の 1 行まで）。
- `tools/build_manifest.py` — atom のフロントマターの `jit:` ブロックから注入リストを作り直す。
- `tools/lint_frontmatter.py` — フロントマター検査（必須項目 · 許容値 · 名前 · 正規表現 · リンク · 振り返りのファイル名）。
- `tools/atom_autoscore.py` — 振り返りに再登場した回数と新しさで atom の点数を付け直す。
- `tools/extract_session_digest.py` · `tools/retro_inbox.py` — その日の会話記録と振り返りの受信箱を 1 枚にまとめる · 受信箱に 1 行入れる（振り返りの材料）。
- `.claude/commands/` — コマンド 6 個: `memory` · `memory-optimize` · `scan-pii` · `clean-repo` · `explain` · `sync`（非公開メモリリポジトリの点検）。
- `.claude/statusline.py` — ステータスライン（コンテキスト使用量バー、Claude Code）。

## 2. 使い方（フォルダごと開く）

1. Python 3.8 以上、git。
2. このリポジトリを取得し、そのフォルダでエージェントを起動します。

| ツール | 読む指示ファイル | フック設定 | 最初の 1 回 |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | フォルダを開く |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | フォルダで `codex` → プロジェクトのフックを信頼して承認 |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json`（プロンプトフック名だけ `BeforeAgent`） | フォルダで `gemini` |
| **Grok Build** | `AGENTS.md` | `.claude/settings.json` をそのまま読む | `grok` → `/hooks-trust` |

3. 確認:
   - `python tools/kit_selfcheck.py` を実行し、すべての項目が ✅ か見ます。
   - エージェントに「사이드 프로젝트 일정 공유 도구 어디까지 했지?」と聞きます。例のメモリが韓国語なので、この韓国語の文で試してください。例のメモリが先に出てくれば成功です。

- フックは 4 つのツールとも「stdin で JSON を受け取り、stdout JSON の `hookSpecificOutput.additionalContext` をコンテキストに付ける」同じ規約を使います。だからフックは 1 組で、ツールごとに設定ファイルと指示ファイルの名前だけが違います。
- Claude Code はスキルを自分で見つけます。ほかのツールは `AGENTS.md` · `GEMINI.md` の末尾のスキル一覧を見て `SKILL.md` を読み、従います。
- `compact_handoff.py` は Claude Code の圧縮イベントと会話記録の形式を使うため、Claude Code にだけ登録しています。ほかのツールでは何もせずに終わります。

## 3. 自分のものにする

1. `memory/` の例を消し、自分のルール · 決定 · フィードバックを atom 1 つに 1 件ずつ書きます。新しい atom は `python tools/new_atom.py <type> <name> "<1 行>" --regex "<条件>"` で作り、`python tools/build_manifest.py` → `python tools/lint_frontmatter.py` → `python tools/jit_check.py` の順で更新 · 検査します。フロントマターの構造は `SCHEMA.md`、振り返りと昇格の手順は `retro` スキルにあります。
2. `CLAUDE.md` を自分のルールに直したら `python tools/sync_agent_docs.py` を実行します。
3. メモリを非公開で保管するなら、`memory/` の中で `git init` して**非公開**リモートを付けます。`hub_git_sync.py` がセッションの開始 · 終了ごとに送ります。⚠ 個人メモリをこの公開キットの fork にコミットしないでください。
4. セッション役割を使うなら、起動スクリプトで `CLAUDE_ROLE` を設定します（例: `집허브` = ハブ）。役割表は `memory/rnr.md`。

**グローバルインストール**（どのフォルダでも使う）

- フックを `~/.claude/hooks/` にコピーし、`global-settings.example.json` を `~/.claude/settings.json` にマージします。
- メモリは `~/.claude/projects/<プロジェクトキー>/memory/` に置き、`CLAUDE_MEMORY_PROJECT_KEY` にそのフォルダ名を入れます。別の場所なら `HARNESS_MEMORY_DIR` を使います。
- メモリを探す順番: `HARNESS_MEMORY_DIR` → キット内の `memory/` → 開いたフォルダの `memory/` → `~/.claude/projects/<キー>/memory/`

## 4. 本

- 📖 **[ゲームプランナーのための AI 実務ワークフロー](https://github.com/eremes81/game-design-ai-practice-ja)** — このハーネスを一から作っていく記録（1.3 メモリ · 権限 · 設定、第 21 部 自己改善、第 24 部 運用）。GitHub で全文無料 · 7 言語版。
- 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)**（ハンビットメディア、2026、韓国語）— 非開発職の会社員向けの本。付録が [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.ja.md)。

## 5. ライセンス

MIT — `LICENSE` を参照。自由に使い、直し、共有してください。
