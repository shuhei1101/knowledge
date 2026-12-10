# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/f1c473a/.github/workflows/test.yml) | テストの全件実行のワークフロー | `test`・`cache` の両ジョブの step「Python のキャッシュを復元する」が `~/.local/share/uv/python` を指す。`UV_PYTHON_PREFERENCE` の指定が無く（既定の `managed`）、ランナーに同じバージョンの Python があると uv が Python を入れない |
| インターフェース定義 | [IF-352-1](https://github.com/shuhei1101/knowledge/blob/f1c473a/docs/interface/IF-352-1.yml.yaml) | テストの全件実行のワークフロー | constraint「uv が入れた Python のキャッシュ」が `~/.local/share/uv/python` を記載している |
| 外部ライブラリ | [LIB-658-2](https://github.com/shuhei1101/knowledge/blob/f1c473a/docs/library/LIB-658-2.yaml) | astral-sh/setup-uv | 動作確認に「uv が入れた Python は uv のキャッシュのフォルダの外に入り、`enable-cache` では保存されない」とある |
| 外部ライブラリ | [LIB-658-1](https://github.com/shuhei1101/knowledge/blob/f1c473a/docs/library/LIB-658-1.yaml) | actions/cache | 動作確認に `uv-python-` のキーの復元を記載している |
| テスト | [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/f1c473a/tests/e2e/workflow/test_test_yml.py) | IF-352-1 のフローごとの E2E テスト（層 TL-6） | step「Python のキャッシュを復元する」の結論を `success` で確認し、保存の有無は確認しない |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| Python の入れ先 | `test` と `cache` のジョブの `env` に `UV_PYTHON_PREFERENCE: only-managed` を指定し、uv が管理する Python を既定の入れ先 `~/.local/share/uv/python` に入れる。step「Python のキャッシュを復元する」の `path` とキーは変えない | 決めた経緯は [要件](./要件.mark.md) の `### Python の入れ先の扱い`（案 A） |
| 保存の確認 | 作業ブランチで `layer: unit`・`layer: integration` を層ごとに 2 回ずつ動かし、1 回目の Post の step が保存し、2 回目が `Cache restored from key: uv-python-` で復元することを確認する | `cache` のジョブはマージの後の反映作業で確認する |
| インターフェース定義 | IF-352-1 の constraint「uv が入れた Python のキャッシュ」を、決めた入れ先と指定に合わせる | 全ての文書の検査の workflow の突き合わせに合格させる |
| 外部ライブラリの設計書 | LIB-658-2 の動作確認を、uv が Python を入れる場所と条件の確認結果に合わせる | - |
| E2E テスト | `tests/e2e/workflow/test_test_yml.py` で、step「Python のキャッシュを復元する」の保存か復元を確認する | テスト実行方法の TL-6 |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| インターフェース定義設計 | `e5b1cd5..5752304` | - |
| インターフェース定義設計 | `9a0d21c..afb4fa6` | レビューの指摘の修正（tool:uv のタグ） |

## テスト結果

なし（実装の工程で記入する）
