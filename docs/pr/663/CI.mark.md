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

## 実装

| 項目 | 内容 |
| --- | --- |
| 実装 | `.github/workflows/test.yml` の `test`・`cache` のジョブの `env` に `UV_PYTHON_PREFERENCE: only-managed` を追加した（[3de6812](https://github.com/shuhei1101/knowledge/commit/3de6812)）。step「Python のキャッシュを復元する」の `path` とキーは変えない |
| 外部ライブラリの設計書 | 使用する `actions/cache`（LIB-658-1）・`astral-sh/setup-uv`（LIB-658-2）は動作確認済み。LIB-658-2 の動作確認に、uv が Python を入れる条件と入れ先をドキュメント修正の工程で追記した |
| 書いた開発コマンド | なし（workflow の `env` の追加で、開発コマンド・テスト実行方法のコマンドは変わらない） |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| インターフェース定義設計 | `e5b1cd5..5752304` | - |
| インターフェース定義設計 | `9a0d21c..afb4fa6` | レビューの指摘の修正（tool:uv のタグ） |

## テスト結果

### 単体

なし（変えたのは workflow のファイルと文書だけで、規約『V字モデル』の対応表で対応する単体テストが無い）

### lint・全ての文書の検査

| コマンド | 結果 | 補足 |
| --- | --- | --- |
| テスト実行方法の TL-1（lint） | ✅ | actionlint を含めて違反なし<br>`テスト結果/20261211052322_3de6812_lint.log` |
| 全ての文書の検査（`scripts/check_all.py`） | ✅ | 436 件・違反 0 件（IF-352-1 と `test.yml` の突き合わせを含む）<br>`テスト結果/20261211052322_3de6812_全ての文書の検査.log` |

### 結合テストの実行範囲

#### workflow の E2E テスト（TL-6）

<!-- table: {"kind": "data"} -->

| 変更したファイル | 結果 | 実行する結合テスト | 結合テストが無いエントリーポイント |
| --- | --- | --- | --- |
| `.github/workflows/test.yml` | R7（IF-352-1 の `test_file` が指す） | `tests/e2e/workflow/test_test_yml.py`（全件。全てのフローが `test` のジョブの `env` の下で動き、`test_normal_when_cache_restored` は期待値に `uv-python-` の復元が加わる） | - |
| `docs/interface/IF-352-1.yml.yaml` | R7（`test.yml` の設計書。テストのフローと期待値を決める） | `tests/e2e/workflow/test_test_yml.py`（同上） | - |
| `docs/library/LIB-658-2.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/CI.mark.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/README.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/requirements.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/tasks.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/テスト結果/20261211052322_3de6812_lint.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/テスト結果/20261211052322_3de6812_全ての文書の検査.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/反映作業/developのPythonのキャッシュの確認/dry-run.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/反映作業/developのPythonのキャッシュの確認/実行.sh` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/反映作業/developのPythonのキャッシュの確認/疎通確認.sh` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/反映作業/developのPythonのキャッシュの確認/確認.sh` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/反映作業/index.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/要件.mark.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/files.yml` | R7（workflow の E2E テストは参照しない） | - | - |
| `tests/e2e/workflow/test_test_yml.py` | R2（結合テストのファイル） | `tests/e2e/workflow/test_test_yml.py` | - |
| `docs/pr/663/テスト結果/20261211054027_9ff9488_結合テスト.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/663/テスト結果/20261211054027_9ff9488_lint.log` | R7（workflow の E2E テストは参照しない） | - | - |

<!-- /table -->

#### 結合テスト（TL-3）

<!-- table: {"kind": "data"} -->

| 変更したファイル | 結果 | 実行する結合テスト | 結合テストが無いエントリーポイント |
| --- | --- | --- | --- |
| `.github/workflows/test.yml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、workflow のファイルを読まない） | - | - |
| `docs/interface/IF-352-1.yml.yaml` | R7（同上） | - | - |
| `docs/library/LIB-658-2.yaml` | R7（同上） | - | - |
| `docs/pr/663/CI.mark.md` | R7（同上） | - | - |
| `docs/pr/663/README.md` | R7（同上） | - | - |
| `docs/pr/663/requirements.yaml` | R7（同上） | - | - |
| `docs/pr/663/tasks.yaml` | R7（同上） | - | - |
| `docs/pr/663/テスト結果/20261211052322_3de6812_lint.log` | R7（同上） | - | - |
| `docs/pr/663/テスト結果/20261211052322_3de6812_全ての文書の検査.log` | R7（同上） | - | - |
| `docs/pr/663/反映作業/developのPythonのキャッシュの確認/dry-run.log` | R7（同上） | - | - |
| `docs/pr/663/反映作業/developのPythonのキャッシュの確認/実行.sh` | R7（同上） | - | - |
| `docs/pr/663/反映作業/developのPythonのキャッシュの確認/疎通確認.sh` | R7（同上） | - | - |
| `docs/pr/663/反映作業/developのPythonのキャッシュの確認/確認.sh` | R7（同上） | - | - |
| `docs/pr/663/反映作業/index.yaml` | R7（同上） | - | - |
| `docs/pr/663/要件.mark.md` | R7（同上） | - | - |
| `docs/pr/files.yml` | R7（同上） | - | - |
| `tests/e2e/workflow/test_test_yml.py` | R7（同上。TL-6 のテスト） | - | - |
| `docs/pr/663/テスト結果/20261211054027_9ff9488_結合テスト.log` | R7（同上） | - | - |
| `docs/pr/663/テスト結果/20261211054027_9ff9488_lint.log` | R7（同上） | - | - |

<!-- /table -->

### 結合

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/9ff9488/tests/e2e/workflow/test_test_yml.py) | 全実行 | 変更 | ✅ | 5 テスト pass。`test_normal_when_cache_restored` に step「Python のキャッシュを復元する」の `Cache restored from key: uv-python-` の確認を追加した<br>`テスト結果/20261211054027_9ff9488_結合テスト.log` |

lint（TL-1）も 9ff9488 で違反なし（`テスト結果/20261211054027_9ff9488_lint.log`）。

### ランナーでの確認

規約『Git フックと CI で動かすもの』の「ランナーで動いたことを確認してからマージする」のとおり、作業ブランチの `test.yml`（[9ff9488](https://github.com/shuhei1101/knowledge/commit/9ff9488)）を層ごとに 2 回ずつ動かした。

<!-- table: {"kind": "data"} -->

| 起動 | 実行 | 結論 | 確認したこと |
| --- | --- | --- | --- |
| `layer: unit`（1 回目） | [48641021756](https://github.com/shuhei1101/knowledge/actions/runs/48641021756) | success | `Cache not found` の後、uv が `cpython-3.14.10`・`cpython-3.12.16` を取得し、Post の step が `uv-python-Linux-3a8a28c8…` を保存した（`Path Validation Error` なし）。343 件・54 件 pass |
| `layer: integration`（1 回目） | [48641021986](https://github.com/shuhei1101/knowledge/actions/runs/48641021986) | success | unit の 1 回目と同時に動き、同じキーを先に unit が保存したため `Unable to reserve cache … another job may be creating this cache` で保存しなかった（`Path Validation Error` なし）。83 件 pass |
| `layer: unit`（2 回目） | [48641156061](https://github.com/shuhei1101/knowledge/actions/runs/48641156061) | success | `Cache restored from key: uv-python-Linux-3a8a28c8…` で復元し、Python を取得しなかった |
| `layer: integration`（2 回目） | [48641306794](https://github.com/shuhei1101/knowledge/actions/runs/48641306794) | success | 同じキーで復元し、Python を取得しなかった |

<!-- /table -->

`cache` のジョブ（`push`・`schedule`）は、マージの後の反映作業 `developのPythonのキャッシュの確認` で確認する。
