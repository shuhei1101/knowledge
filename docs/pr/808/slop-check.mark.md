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
| `hooks.json` | `timeout` を明示する | `未確定`。案と推奨は[要件](./要件.mark.md)の「slop-check のフックの上限」 |
| 結合テストの待ち | フックの上限に合わせる | - |

## テスト結果

未実施
