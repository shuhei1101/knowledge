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

関係する単体テストは無い。`test_test_yml.py` は入力と期待値のパスを差し替えた。コードの合格後に、パスを差し替えた 3 件を TL-6 の個別実行で確認する。結合テストの実行範囲は、[検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) に記載する。
