# slop-check

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| ドキュメント | [docs/scenario/SC-148-1.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/scenario/SC-148-1.yaml) | エージェントが書き込んだ中身の AI slop の単語を通知される | PostToolUse の照合のみ。今回は対応表の行の追加で、シナリオの記述は変わらない |
| ドキュメント | [docs/interface/IF-148-1.py.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/interface/IF-148-1.py.yaml) | 書き込んだ中身の照合 | 変更しない |
| ドキュメント | [docs/interface/IF-148-2.py.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/interface/IF-148-2.py.yaml) | 対応表のコピーの作成 | 文体のルールのコピーの作成を同じ構成で加える。この定義を広げるか、別の定義を新設するかはインターフェース定義設計で決める |
| ドキュメント | [docs/module/MOD-148-1.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/module/MOD-148-1.yaml) | slop-check / hooks | PostToolUse のフックのみを記載している |
| 実装 | [plugins/slop-check/hooks/hooks.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/hooks.json) | フックの登録 | `PostToolUse` の行のみ |
| 実装 | [plugins/slop-check/.claude-plugin/plugin.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/.claude-plugin/plugin.json) | プラグイン slop-check の定義 | 説明が書き込み後の通知のみ |
| 実装 | [.claude-plugin/marketplace.json](https://github.com/shuhei1101/knowledge/blob/develop/.claude-plugin/marketplace.json) | マーケットプレイスの定義 | slop-check の説明が書き込み後の通知のみ |
| 実装 | [plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json) | 対応表のコピー | 対応表に行を追加した後に再作成する |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| シナリオ | 新規の単一ユースケース「エージェントがセッションの開始時に文体のルールを注入される」を作る。利用者がプラグインを導入した状態から、開始・再開・圧縮の後にエージェントへ 5 ルールが渡るまでを記載する | 配布物のフックの登録を変えるため、利用者の入れ方で入れて起動する流れを含める |
| インターフェース定義 | SessionStart の入力を受け、文体のルールのコピーの `text` を `hookSpecificOutput.additionalContext` で返却するフック「文体のルールの注入」（IF-685-1）を新規に定義する。コピーを読み込めない場合は何も返却せず、終了コード 0 で終わる | 注入文の本文はフックのスクリプトに持たず、コピーは「文体のルールのコピーの作成」（IF-685-2、検査と変換のスクリプトの計画書）が作る |
| モジュール構成 | `plugins/slop-check/hooks/session-start/` に Python の標準ライブラリのみの単一ファイルのスクリプトを配置し、`slop-check / hooks` の構成に加える | PostToolUse のフックと同じく `python3` で起動する |
| フックの登録 | `hooks.json` に `SessionStart` の行を追加する。PostToolUse の行は変えない | - |
| プラグインとマーケットプレイスの説明 | セッションの開始時に文体のルールを注入することを説明に加える | - |
| テスト | SessionStart のフックの単体テストと、子プロセスで起動する結合テストを追加する | 規約『V字モデル』の対応どおり |

注入する 5 ルールの原本は、規約『文章の書き方』の 5 ルールの項目にする。
「対応表のコピーの作成」と同じく生成のコマンドでフックが読み込むコピーを作り、全ての文書の検査で原本とコピーの一致を確認する。
原本が 1 か所になり、規約の修正時に注入文の修正漏れを検査で止められる（[レビューの指摘](https://github.com/shuhei1101/knowledge/pull/685#discussion_r4964605075) で確定）。

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| 単一ユースケース設計 | `20e2b8d..29978c6` | - |
| 単一ユースケース設計 | `740c536..04f9a77` | レビューの指摘の修正 |
| インターフェース定義設計 | `8c5a44d..0ee636f` | IF-685-1・IF-685-2 を新設し、IF-72-3 に文体のルールのコピーの一致を追加 |
| インターフェース定義設計 | `f0e5057..6a3a97e` | レビューの指摘の修正 |
| モジュール構成設計 | `f988581..573f738` | MOD-685-1 を新設し、MOD-148-1・LAY-72-1 にフックを追加 |
| モジュール構成設計 | `88de052..727d669` | レビューの指摘の修正 |

## テスト結果

未実施。
