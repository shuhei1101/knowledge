# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| ドキュメント | [docs/interface/IF-352-1.yml.yaml](https://docs.shuhdev.com/knowledge/docs/interface/IF-352-1.yml.yaml?rev=develop) | テスト実行のワークフロー | 更新対象。`paths` の入力例に、削除する `test_build_style_rules.py` を使用している |
| テスト | [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | ワークフローの E2E テスト | 同じパスを入力と期待値に使用している |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/develop/.github/workflows/test.yml) | ワークフロー | 変更しない |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| 入力例のパス | 残存する別の結合テストに差し替え、設計書とテストを一致させる | 差し替え先は、同じ入力例の `test_build_word_list.py` と重複しないものをインターフェース定義設計で選定する |

## テスト結果

未実施
