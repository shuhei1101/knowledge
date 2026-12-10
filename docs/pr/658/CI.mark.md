# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/7a7b894e0bbcd47da56730b79e4ce9a681d2c598/.github/workflows/test.yml) | テストの全件実行のワークフロー | `astral-sh/setup-uv` はキャッシュを持たず、`npm ci --prefix scripts/lint` を毎回実行する |
| インターフェース定義 | [IF-352-1](https://github.com/shuhei1101/knowledge/blob/7a7b894e0bbcd47da56730b79e4ce9a681d2c598/docs/interface/IF-352-1.yml.yaml) | テストの全件実行のワークフロー | 起動は `workflow_dispatch` だけ。使用する Action に `actions/cache` が無い |
| テスト | [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/7a7b894e0bbcd47da56730b79e4ce9a681d2c598/tests/e2e/workflow/test_test_yml.py) | IF-352-1 のフローごとの E2E テスト（層 TL-6） | キャッシュの復元とキャッシュの作成のフローが無い |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| Python の依存 | `setup-uv` の `enable-cache` を有効にして `prune-cache: false` を指定し、`cache-dependency-glob` を Python の依存のバージョンを固定したファイル（`test.yml`）にする。uv が入れた Python のフォルダ（`UV_PYTHON_INSTALL_DIR`）も `actions/cache` で同じキーでキャッシュする | `uv.lock` を持たないため。既定の `prune-cache: true` は保存の前に PyPI の wheel を削除し、uv が入れた Python は uv のキャッシュのフォルダの外に入る。実装の工程で prune 有り・無しの 2 回目の所要時間を測り、`## テスト結果` に記録する |
| lint の道具 | `scripts/lint/node_modules` を `actions/cache` で OS と `scripts/lint/package-lock.json` のハッシュをキーにキャッシュし、復元できたときは `npm ci` を飛ばす | - |
| キャッシュの作成 | develop への push で依存を固定したファイルが変わったときと、定期の起動（`cron: '0 18 * * 0,3'`）で、依存を入れてキャッシュを作るジョブを動かす | `test.yml` の `cache` のジョブ（[要件](./要件.mark.md) の案 A） |
| インターフェース定義 | IF-352-1 の起動の条件・`constraints`（使用する Action・ジョブの構成・キャッシュのキー）・フローに、キャッシュの復元と作成を追加する | 全ての文書の検査の workflow の突き合わせに合格させる |
| E2E テスト | `tests/e2e/workflow/test_test_yml.py` に、キャッシュを復元して入れ直しを飛ばすフローのテスト（`test_normal_when_cache_restored`）を追加し、既存のテストの step の並びに追加した step を加える | テスト実行方法の TL-6。キャッシュの作成のフローは `workflow_dispatch` で起動できないためテストを持たず、作業ブランチへの `push` を一時的に追加して確認する |

## 実装

| 項目 | 内容 |
| --- | --- |
| 外部ライブラリの設計書 | `LIB-658-1`（actions/cache）・`LIB-658-2`（astral-sh/setup-uv）を作り、動作確認を記録した |
| 書いた開発コマンド | なし（workflow の変更で、開発コマンド・テスト実行方法の `run_runner` は変わらない） |
| 反映作業 | `developのキャッシュの確認`（マージの後に develop の `cache` のジョブの成功と develop のキャッシュを確かめ、develop から作った検証用のブランチの 1 回目の `layer: unit` が復元することを確かめる） |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| インターフェース定義設計 | `2eabc51..ef37f3e` | - |
| インターフェース定義設計 | `bd5de3d..63b34b3` | レビューの指摘の修正（定期の起動・結合テストの層のブランチ） |
| インターフェース定義設計 | `6a119d5..06d1539` | `cache` のジョブの `if` を mdmark の map が読める `github.event_name != 'workflow_dispatch'` に変更（`\|\|` を含むラベルを map が読めない） |

## テスト結果

### ランナーでの確認

規約『Git フックと CI で動かすもの』の「ランナーで動いたことを確認してからマージする」のとおり、作業ブランチの `test.yml`（[be83055](https://github.com/shuhei1101/knowledge/commit/be83055)）をランナーで動かした。

<!-- table: {"kind": "data"} -->

| 起動 | 実行 | 結論 | 確認したこと |
| --- | --- | --- | --- |
| `layer: unit`（1 回目） | [48595211655](https://github.com/shuhei1101/knowledge/actions/runs/48595211655) | success | キャッシュが無く、step「層の全件を回す」が 11 秒。ジョブの終わりに uv のキャッシュ・`uv-python-` を保存した。`cache` のジョブは `skipped` |
| `layer: unit`（2 回目） | [48595422506](https://github.com/shuhei1101/knowledge/actions/runs/48595422506) | success | uv のキャッシュ・`uv-python-` を `Cache hit` で復元し、step「層の全件を回す」が 3 秒。一致したキャッシュは保存し直さなかった |
| `layer: integration`（1 回目） | [48595554426](https://github.com/shuhei1101/knowledge/actions/runs/48595554426) | success | lint の道具のキャッシュが無く、step「lint の道具を入れる」が 7 秒で動いた。結合テストの層は 83 件 pass（スキーマの記載例を変えたことによる `schemas/` の結合テストを含む） |
| `layer: integration`（2 回目） | [48595997373](https://github.com/shuhei1101/knowledge/actions/runs/48595997373) | success | `lint-node-modules-` を復元し、step「lint の道具を入れる」が `skipped`。83 件 pass |
| 作業ブランチへの `push`（一時的に `on.push.branches` に作業ブランチを追加した [ddc4f7d](https://github.com/shuhei1101/knowledge/commit/ddc4f7d)、[87b8951](https://github.com/shuhei1101/knowledge/commit/87b8951) で除外） | [48597143146](https://github.com/shuhei1101/knowledge/actions/runs/48597143146) | success | `cache` のジョブが動き、`test` のジョブは `skipped`。step「Python の依存を入れる」が 5 秒で終わり、ジョブの終わりにキャッシュを保存した |

<!-- /table -->

### prune-cache の比較

一時的に `prune-cache: true` にした（[ad26c47](https://github.com/shuhei1101/knowledge/commit/ad26c47)、[bed637a](https://github.com/shuhei1101/knowledge/commit/bed637a) で戻した）`layer: unit` の 2 回目（[48596966897](https://github.com/shuhei1101/knowledge/actions/runs/48596966897)）は、step「層の全件を回す」が 5 秒、step「uv を入れる」の復元が 4 秒だった。
`prune-cache: false` の 2 回目（3 秒・3 秒）より遅いため、設計どおり `prune-cache: false` にした。

### npx が取得する mdmark

手元（WSL）で、空の npm のキャッシュから `npx -y github:shuhei1101/mdmark#develop --help` を実行すると 52 秒、キャッシュが残った 2 回目は 6 秒だった。
`MDMARK_REF` が `develop` でバージョンが固定されていないため、キーをハッシュにできない。スコープ外の行に測った値を記載した。

### 結合テストの実行範囲

#### workflow の E2E テスト（TL-6）

<!-- table: {"kind": "data"} -->

| 変更したファイル | 結果 | 実行する結合テスト | 結合テストが無いエントリーポイント |
| --- | --- | --- | --- |
| `.github/workflows/test.yml` | R7（IF-352-1 の `test_file` が指す） | `tests/e2e/workflow/test_test_yml.py`（全件。既存の 4 件の step の並びに追加した step を加え、`test_normal_when_cache_restored` を新規作成する） | - |
| `docs/architecture/ARCH-72-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/checksheet/checksheet-review-interface-module.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/interface/IF-352-1.yml.yaml` | R7（`test.yml` の設計書。テストのフローを決める） | `tests/e2e/workflow/test_test_yml.py`（同上） | - |
| `docs/library/LIB-658-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/library/LIB-658-2.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/library/README.mark.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/library/index.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/CI.mark.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/README.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/requirements.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/tasks.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211012621_06d1539_全ての文書の検査.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211013123_ecf14af_全ての文書の検査.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211014817_be83055_lint.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211015713_209d3cc_結合テスト.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/反映作業/developのキャッシュの確認/dry-run.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/反映作業/developのキャッシュの確認/実行.sh` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/反映作業/developのキャッシュの確認/疎通確認.sh` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/反映作業/developのキャッシュの確認/確認.sh` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/反映作業/index.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/文書.mark.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/要件.mark.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/files.yml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/rule/dev-hook-ci-scope.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/scenario/SC-352-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/template/template-interface.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `files.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211020439_bf53c8f_結合テスト.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211022223_ddab596_結合テスト.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211023041_a902850_結合テスト.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211025526_1c9e6ba_結合テスト.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211030511_1c9e6ba_lint.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211031259_85dd0de_結合テスト.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `schemas/design/interface.schema.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `tests/e2e/workflow/conftest.py` | R2（結合テストの補助。`test_test_yml.py` だけが使用する） | `tests/e2e/workflow/test_test_yml.py` | - |
| `tests/e2e/workflow/test_test_yml.py` | R2（結合テストのファイル） | `tests/e2e/workflow/test_test_yml.py` | - |

<!-- /table -->

#### 結合テスト（TL-3）

<!-- table: {"kind": "data"} -->

| 変更したファイル | 結果 | 実行する結合テスト | 結合テストが無いエントリーポイント |
| --- | --- | --- | --- |
| `.github/workflows/test.yml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/architecture/ARCH-72-1.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/checksheet/checksheet-review-interface-module.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/interface/IF-352-1.yml.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/library/LIB-658-1.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/library/LIB-658-2.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/library/README.mark.md` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/library/index.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/CI.mark.md` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/README.md` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/requirements.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/tasks.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/テスト結果/20261211012621_06d1539_全ての文書の検査.log` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/テスト結果/20261211013123_ecf14af_全ての文書の検査.log` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/テスト結果/20261211014817_be83055_lint.log` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/テスト結果/20261211015713_209d3cc_結合テスト.log` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/反映作業/developのキャッシュの確認/dry-run.log` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/反映作業/developのキャッシュの確認/実行.sh` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/反映作業/developのキャッシュの確認/疎通確認.sh` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/反映作業/developのキャッシュの確認/確認.sh` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/反映作業/index.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/文書.mark.md` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/要件.mark.md` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/files.yml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/rule/dev-hook-ci-scope.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/scenario/SC-352-1.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/template/template-interface.yaml` | R7（`test_check_all.py` の `test_normal_when_repository_schemas` がリポジトリの `schemas/` と `docs/template/` をコピーして全ての文書の検査を通す） | `tests/integration/scripts/test_check_all.py` | - |
| `files.yaml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/pr/658/テスト結果/20261211020439_bf53c8f_結合テスト.log` | R7（結合テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211022223_ddab596_結合テスト.log` | R7（結合テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211023041_a902850_結合テスト.log` | R7（結合テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211025526_1c9e6ba_結合テスト.log` | R7（結合テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211030511_1c9e6ba_lint.log` | R7（結合テストは参照しない） | - | - |
| `docs/pr/658/テスト結果/20261211031259_85dd0de_結合テスト.log` | R7（結合テストは参照しない） | - | - |
| `schemas/design/interface.schema.yaml` | R7（`test_check_all.py` の `test_normal_when_repository_schemas` がリポジトリの `schemas/` と `docs/template/` をコピーして全ての文書の検査を通す） | `tests/integration/scripts/test_check_all.py` | - |
| `tests/e2e/workflow/conftest.py` | R7（`tests/integration/` は参照しない。workflow の E2E テストで TL-6 の層） | - | - |
| `tests/e2e/workflow/test_test_yml.py` | R7（`tests/integration/` は参照しない。workflow の E2E テストで TL-6 の層） | - | - |

<!-- /table -->

実行する結合テストは `tests/integration/scripts/test_check_all.py` だけだが、TL-3 の `run_runner` はファイルを絞れないため、層の全件を回した（[実行](https://github.com/shuhei1101/knowledge/actions/runs/48599170316)・[ログ](./テスト結果/20261211015713_209d3cc_結合テスト.log)。83 件 pass）。

### 結合（workflow の E2E テスト・TL-6）

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| `tests/e2e/workflow/test_test_yml.py` | 全実行 | 変更 | ✅ | 5 件 pass（`test_normal_when_cache_restored` を新規作成、既存の 4 件の step の並びに `Python のキャッシュを復元する`・`lint の道具のキャッシュを復元する` を追加）<br>`テスト結果/20261211025526_1c9e6ba_結合テスト.log` |
| `tests/e2e/workflow/test_test_yml.py` | 全実行 | 実行のみ | ✅ | `conftest.py` の参照の間隔を REST API の上限から導いた 19 秒にした後に回し直し、5 件 pass<br>`テスト結果/20261211031259_85dd0de_結合テスト.log` |

途中の 3 回の実行は workflow ではなくテストの待ち方で失敗し、`tests/e2e/workflow/conftest.py` を修正した。

| 実行 | 失敗 | 原因と修正 |
| --- | --- | --- |
| `テスト結果/20261211020439_bf53c8f_結合テスト.log` | `test_normal_when_cache_restored`（実行の結論が空） | `gh run watch` が実行の終わる前に戻った。実行そのものは成功していた。終わっていなければ待ち直すようにした（[ddab596](https://github.com/shuhei1101/knowledge/commit/ddab596)） |
| `テスト結果/20261211022223_ddab596_結合テスト.log` | `test_normal_when_integration`（`gh run view` が 0 以外） | GitHub の API の一時的な失敗。実行そのものは成功していた。失敗しても上限まで待ち直すようにした（[a902850](https://github.com/shuhei1101/knowledge/commit/a902850)） |
| `テスト結果/20261211023041_a902850_結合テスト.log` | 5 件（`gh workflow run` が 0 以外） | `gh` のトークンの REST API の 1 時間の上限（5000 回）を使い切っていた。`gh run watch` は 1 回の参照で REST API を 3 回（実行・workflow・ジョブの一覧）呼ぶ（`GH_DEBUG=api` で実測）ため、既定の 3 秒では 1 つの待ちで 1 時間に 3600 回を使う。参照の間隔と待ち直しを広げ（[1c9e6ba](https://github.com/shuhei1101/knowledge/commit/1c9e6ba)）、規約『資源の値の決め方』で 5000 ×（1 − 0.2）÷ 同時に待つ 7 ÷ 3 から 19 秒に導いて（[85dd0de](https://github.com/shuhei1101/knowledge/commit/85dd0de)）、上限が戻ってから回し直した |

### 単体・lint

- 変更は workflow と文書だけで、規約『V字モデル』の対応表で関係する単体テストは無い
- lint の層（TL-1）は違反なし（actionlint・`uses:` のバージョンの確認を含む。実装の後の [ログ](./テスト結果/20261211014817_be83055_lint.log)・結合テスト作成の後の [ログ](./テスト結果/20261211030511_1c9e6ba_lint.log)）
- 全ての文書の検査は違反 0 件
