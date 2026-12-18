# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/78e5eb42428ee21dc6f8c3f5d71bf0a6bc0b5f3b/.github/workflows/test.yml) | テストの全件実行のワークフロー | step 名「lint の道具のキャッシュを復元する」「mdmark の参照先の commit を取得する」が 2 ジョブずつにある |
| 実装 | [.github/workflows/pages.yml](https://github.com/shuhei1101/knowledge/blob/78e5eb42428ee21dc6f8c3f5d71bf0a6bc0b5f3b/.github/workflows/pages.yml) | 公開文書の配信のワークフロー | step 名「公開の文書を 1 枚の HTML にまとめる」は名詞句が別々で「の」が続かないため変えない |
| 実装 | [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/78e5eb42428ee21dc6f8c3f5d71bf0a6bc0b5f3b/tests/e2e/workflow/test_test_yml.py) | test.yml の E2E テスト | step 名を期待値の定数とコメントに持つ |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| step 名 | インターフェース定義（IF-352-1）で改名した step 名と同じ名前に改名する（インターフェース定義設計の commit で合わせた） | 全ての文書の検査が、workflow の step 名とインターフェース定義の一致を比べる |
| E2E テスト | step 名の定数・期待値・コメントを改名後の名前に合わせる | ジョブの結論を step 名で参照するため、合わせないと E2E が失敗する |

## テスト結果
