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
| `pages.yml` の `build` | 15 分にする | Pages 成果物の作成の全体の上限 10 分に、余裕 50% を加える |
| `pages.yml` の `deploy` | 15 分にする | 内側の `actions/deploy-pages` の待ち 10 分に、余裕 50% を加える |
| `actions/deploy-pages` の `timeout` | 600000 ミリ秒（10 分）を明示する | Action が受け付ける最大の値で、大きい値を指定しても 10 分になる（[deployment.js](https://github.com/actions/deploy-pages/blob/v4/src/internal/deployment.js)） |
| `test.yml` | 20 分にする | 根拠は[要件](./要件.mark.md)の点検対象の一覧 |
| 上書き | リポジトリの変数（`vars`）が無い場合に既定値を使用する | `timeout-minutes` が式を受け付けることを、検証用のブランチの [実行](https://github.com/shuhei1101/knowledge/actions/runs/52228135312) で確認した（変数が無い場合の既定値 1 分で打ち切られた） |
| E2E テスト | `_WATCH_SEC` は `timeout-minutes` + 5 分の 25 分にし、設定から読み込む | `_POLL_SEC` は変更しない |

ワークフローを変更するため、マージの前に、作業ブランチをランナーで実行して確認する。

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| インターフェース定義設計 | `6af6625..a48b9f3` | - |
| インターフェース定義設計 | `a48b9f3..b10adec` | レビューの指摘の修正 |
| インターフェース定義設計 | `fd9ad64..6932404` | レビューの指摘による値の決め直し |

## テスト結果

[検査と変換のスクリプト](./検査と変換のスクリプト.mark.md)の `## テスト結果` にまとめて記載する。
