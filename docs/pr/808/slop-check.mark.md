# slop-check

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [plugins/slop-check/hooks/hooks.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/hooks.json) | PostToolUse で照合スクリプトを起動する | `timeout` の指定が無い |
| ドキュメント | IF-148-1 | 処理時間を「Claude Code の既定の打ち切りに任せる」と定める | 更新対象 |
| テスト | [tests/integration/slop-check/conftest.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/integration/slop-check/conftest.py) | フックの子プロセスを 30 秒まで待つ | 更新対象 |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| `hooks.json` | `timeout` に 30 秒を明示する | ユーザー設定では上書きできない。確認ログの決定は 600 秒のため、`未確定`（レビューの合格後に、ユーザーへ再度確認する） |
| 結合テストの待ち | フックの上限に合わせる | - |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| インターフェース定義設計 | `6af6625..a48b9f3` | - |
| インターフェース定義設計 | `a48b9f3..b10adec` | レビューの指摘の修正 |
| インターフェース定義設計 | `fd9ad64..6932404` | レビューの指摘による値の決め直し |

## テスト結果

[検査と変換のスクリプト](./検査と変換のスクリプト.mark.md)の `## テスト結果` にまとめて記載する。
