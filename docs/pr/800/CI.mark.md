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
| 入力例のパス | `tests/integration/scripts/test_build_templates.py` に差し替え、設計書とテストを一致させる | 同じ入力例の `test_build_word_list.py` と重複せず、2 ファイルの合計が手元で約 3 秒と短い |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| インターフェース定義設計 | `00e8dae..e7f0998` | - |

## テスト結果

関係する単体テストは無い。結合テストの実行範囲は、[検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) に記載する。

### E2E

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | `test_normal_when_paths_specified` | 変更 | ✓ | 入力と期待値のパスを差し替えた<br>`テスト結果/20261228015212_ed5686b_E2Eテスト.log` |
| [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | `test_error_when_path_outside_layer` | 変更 | ✓ | 入力と期待値のパスを差し替えた<br>`テスト結果/20261228015212_ed5686b_E2Eテスト.log` |
| [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | `test_error_when_paths_with_unit` | 変更 | ✓ | 入力と期待値のパスを差し替えた<br>`テスト結果/20261228015212_ed5686b_E2Eテスト.log` |
