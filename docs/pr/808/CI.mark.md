# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/pages.yml](https://github.com/shuhei1101/knowledge/blob/develop/.github/workflows/pages.yml) | `build`・`deploy` を 5 分で打ち切る | 直近の成功 100 回の所要時間は最大 177 秒（ジョブの待ちを含む） |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/develop/.github/workflows/test.yml) | `test`・`cache` を 40 分で打ち切る | 直近の成功 100 回の所要時間は最大 177 秒（同上） |
| ドキュメント | IF-137-2・IF-352-1・NFR-72-1 の NFR-2 | ジョブの上限と導き方 | 更新対象 |
| テスト | [tests/e2e/workflow/conftest.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/conftest.py) | ワークフローの完了を 45 分まで待つ | 更新対象 |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| `pages.yml` の `build` | 内側の上限の合計に余裕を加えた値以上にする | `未確定`。変換は公開の文書の件数だけ順に起動するため、合計の求め方をインターフェース定義設計で決める |
| `pages.yml` の `deploy` | 10 分にする | 長い処理の下限値 |
| `test.yml` | 40 分を下回らない値にする | 結合テストの待ちとの関係を確認して確定する |
| 上書き | リポジトリの変数（`vars`）が無い場合に既定値を使用する | `未確定`。案と推奨は[要件](./要件.mark.md)の「上書きの方法」 |
| E2E テスト | `_WATCH_SEC` を `timeout-minutes` + 5 分に合わせる | `_POLL_SEC` は変更しない |

ワークフローを変更するため、マージの前に、作業ブランチをランナーで実行して確認する。

## テスト結果

未実施
