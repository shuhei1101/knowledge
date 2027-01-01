# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/develop/.github/workflows/test.yml) | `test`・`cache` を 20 分で打ち切る | 失敗した場合の修正対象 |
| テスト | [tests/e2e/workflow/](https://github.com/shuhei1101/knowledge/tree/develop/tests/e2e/workflow) | 実行の完了を 25 分まで待つ | 失敗した場合の修正対象 |
| ドキュメント | [docs/test-procedure/TP-72-1.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/test-procedure/TP-72-1.yaml) | TL-3 の `run_runner` と TL-6 の `run_all` | 変更しない |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| `integration` 層 | develop の先頭で TL-3 の `run_runner` を `paths` を空にして実行する | 要望が全件の実行のため、結合テストの実行範囲で絞らない |
| `tests/e2e/workflow/` | develop の先頭で TL-6 の `run_all` を実行する | - |
| 失敗した場合 | 原因を調べ、`test.yml` かテストを修正して再実行する | 成功した場合は、実装とテストを変更しない |

## テスト結果

