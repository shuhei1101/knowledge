# slop-check

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| ドキュメント | [docs/scenario/SC-148-1.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/scenario/SC-148-1.yaml) | エージェントが書き込んだ中身の AI slop の単語を通知される | PostToolUse の照合のみ。今回は対応表の行の追加で、シナリオの記述は変わらない |
| ドキュメント | [docs/interface/IF-148-1.py.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/interface/IF-148-1.py.yaml) | 書き込んだ中身の照合 | 変更しない |
| ドキュメント | [docs/interface/IF-148-2.py.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/interface/IF-148-2.py.yaml) | 対応表のコピーの作成 | 文体のルールのコピーも作るかはインターフェース定義設計で決める |
| ドキュメント | [docs/module/MOD-148-1.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/module/MOD-148-1.yaml) | slop-check / hooks | PostToolUse のフックのみを記載している |
| 実装 | [plugins/slop-check/hooks/hooks.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/hooks.json) | フックの登録 | `PostToolUse` の行のみ |
| 実装 | [plugins/slop-check/.claude-plugin/plugin.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/.claude-plugin/plugin.json) | プラグイン slop-check の定義 | 説明が書き込み後の通知のみ |
| 実装 | [.claude-plugin/marketplace.json](https://github.com/shuhei1101/knowledge/blob/develop/.claude-plugin/marketplace.json) | マーケットプレイスの定義 | slop-check の説明が書き込み後の通知のみ |
| 実装 | [plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json) | 対応表のコピー | 対応表に行を追加した後に再作成する |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| シナリオ | 新規の単一ユースケース「エージェントがセッションの開始時に文体のルールを注入される」を作る。利用者がプラグインを導入した状態から、開始・再開・圧縮の後にエージェントへ 5 ルールが渡るまでを記載する | 配布物のフックの登録を変えるため、利用者の入れ方で入れて起動する流れを含める |
| インターフェース定義 | SessionStart の入力を受け、5 ルールの注入文を `hookSpecificOutput.additionalContext` で返却するフックを新規に定義する。ルールを読み込めないときは何も返却せず、終了コード 0 で終わる | 注入文の書き方は規約『注入文の書き分けと書き方』に従う |
| モジュール構成 | `plugins/slop-check/hooks/session-start/` に Python の標準ライブラリのみの単一ファイルのスクリプトを配置し、`slop-check / hooks` の構成に加える | PostToolUse のフックと同じく `python3` で起動する |
| フックの登録 | `hooks.json` に `SessionStart` の行を追加する。PostToolUse の行は変えない | - |
| プラグインとマーケットプレイスの説明 | セッションの開始時に文体のルールを注入することを説明に加える | - |
| テスト | SessionStart のフックの単体テストと、子プロセスで起動する結合テストを追加する | 規約『V字モデル』の対応どおり |

`未確定`: 注入する 5 ルールの原本をどこに持つか（決める工程: インターフェース定義設計）

| 案 | 内容 | メリット | デメリット |
| --- | --- | --- | --- |
| A | 規約『文章の書き方』の 5 ルールの項目を原本にし、「対応表のコピーの作成」と同じく生成のコマンドでフックが読み込むコピーを作る。全ての文書の検査で原本とコピーの一致を確認する | 原本が 1 か所になり、規約と注入文が食い違わない | 生成のコマンドと一致の検査が増える |
| B | フックのスクリプトに注入文を定数で持つ | 実装が最小 | 規約と注入文の 2 か所を同時に修正する必要があり、食い違いを検知できない |

推奨: A

対応表とそのコピーで同じ構成を採っており、規約を修正したときに注入文の修正漏れを検査で止められる。

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| 単一ユースケース設計 | `20e2b8d..29978c6` | - |

## テスト結果

未実施。
