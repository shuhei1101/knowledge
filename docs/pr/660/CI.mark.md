# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/.github/workflows/test.yml) | テストの全件実行のワークフロー | uv のキャッシュ・uv が入れた Python・`scripts/lint/node_modules` をキャッシュし、npm のキャッシュ（`~/.npm`）は持たない |
| 実装 | [scripts/_lint.py](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/scripts/_lint.py) | `mdmark_npx_command` | `npx -y github:shuhei1101/mdmark#{MDMARK_REF}` を組み立てる。参照先は [scripts/_common.py](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/scripts/_common.py) の `MDMARK_REF`（`develop`） |
| インターフェース定義 | [IF-352-1](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/docs/interface/IF-352-1.yml.yaml) | テストの全件実行のワークフロー | `constraints` のキャッシュの行・`overall_flow`・`side_effects` に npx の mdmark が無い |
| テスト | [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/tests/e2e/workflow/test_test_yml.py) | IF-352-1 のフローごとの E2E テスト（層 TL-6） | `STEPS` に npx の mdmark のキャッシュの step が無い |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| npx の mdmark のキャッシュ | `test` のジョブの `layer: integration` のときと `cache` のジョブで、`MDMARK_REF` の参照先が指す commit を `git ls-remote` で取得し、`~/.npm/_npx` を OS・Node のメジャー・その commit の SHA をキーに `actions/cache` で保存・復元する。`restore-keys` は指定しない | キーの決め方は [要件](./要件.mark.md) の `### バージョンを固定しない依存のキャッシュのキー`。`~/.npm/_cacache` はキャッシュしない（手元の実測で `_npx` だけの復元が 5 秒、`_cacache` だけの復元が 44 秒） |
| キャッシュの作成 | `cache` のジョブで、復元できなかったときに全ての文書の検査と同じ `npx -y github:shuhei1101/mdmark#{MDMARK_REF}` を `--version` で 1 回実行して mdmark を取得する。develop への `push` の `paths` に `scripts/_common.py` を加える | `--help` は終了コード 1 を返すため `--version` にする |
| インターフェース定義 | IF-352-1 の `constraints`・`overall_flow`・`flows`・`side_effects` に、npx の mdmark のキャッシュの復元と作成を追加する | 全ての文書の検査の workflow の突き合わせに合格させる |
| E2E テスト | `tests/e2e/workflow/test_test_yml.py` の `STEPS` と既存のテストの step の並びに、追加した step を加え、`test_normal_when_cache_restored` で step「mdmark のキャッシュを復元する」のログに `Cache restored from key: mdmark-npx-` の行があることを確認する | テスト実行方法の TL-6。step のログは `gh run view --log` で取得する |

## 実装

| 項目 | 内容 |
| --- | --- |
| 実装 | `.github/workflows/test.yml` の `test`（`layer: integration` だけ）と `cache` のジョブに step「mdmark の参照先の commit を取得する」「mdmark のキャッシュを復元する」、`cache` のジョブに step「mdmark を取得する」を追加し、develop への `push` の `paths` に `scripts/_common.py` を追加した（[089687a](https://github.com/shuhei1101/knowledge/commit/089687a)）。レビューの提案で、step「mdmark の参照先の commit を取得する」の 2 つのジョブのスクリプトを `scripts/mdmark_ref.sh` にまとめた（[a644073](https://github.com/shuhei1101/knowledge/commit/a644073)。`.github/` に中身が 1 つのフォルダを作らないよう、CI のスクリプトを持つ `scripts/` に配置した） |
| 外部ライブラリの設計書 | 使用する `actions/cache` は LIB-658-1 で動作確認済み。mdmark（LIB-137-1）の動作確認をドキュメント修正の工程で追記した |
| 書いた開発コマンド | なし（workflow の変更で、開発コマンド・テスト実行方法の `run_runner` は変わらない） |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| インターフェース定義設計 | `176dc24..b9640eb` | - |
| インターフェース定義設計 | `0e64f2d..732692b` | レビューの指摘の修正（照合する ref の完全な名前・キャッシュの復元のフローの前提） |
| インターフェース定義設計 | `089687a..d8805da` | 実装の工程の全ての文書の検査の違反の修正（step「mdmark の参照先の commit を取得する」へ入る線に `if` を記載） |
| インターフェース定義設計 | `6033342..ebc38e5` | レビューの提案の反映（step「mdmark の参照先の commit を取得する」のスクリプトを `scripts/mdmark_ref.sh` にまとめ、IF-352-1 の `impl_files` と LAY-72-1 に追加） |

## テスト結果

### ランナーでの確認

規約『Git フックと CI で動かすもの』の「ランナーで動いたことを確認してからマージする」のとおり、作業ブランチの `test.yml` をランナーで動かした。

<!-- table: {"kind": "data"} -->

| 起動 | 実行 | 結論 | 確認したこと |
| --- | --- | --- | --- |
| `layer: integration`（1 回目、[089687a](https://github.com/shuhei1101/knowledge/commit/089687a)） | [48625551902](https://github.com/shuhei1101/knowledge/actions/runs/48625551902) | success | step「mdmark の参照先の commit を取得する」が `sha=307b70493357390eb7544987847321a193662912` を出し、step「mdmark のキャッシュを復元する」は `Cache not found`。ジョブの終わりに `mdmark-npx-Linux-node24-307b704…` を保存した（約 26 MB）。step「層の全件を回す」は 83 秒 |
| `layer: integration`（2 回目、[d8805da](https://github.com/shuhei1101/knowledge/commit/d8805da)） | [48626125851](https://github.com/shuhei1101/knowledge/actions/runs/48626125851) | success | 同じ `sha` で `Cache restored from key: mdmark-npx-Linux-node24-307b704…`（復元 2 秒）。一致したキャッシュは保存し直さなかった。step「層の全件を回す」は 56 秒 |
| `layer: integration`（3 回目、スクリプトをまとめた後の [a644073](https://github.com/shuhei1101/knowledge/commit/a644073)） | [48627961167](https://github.com/shuhei1101/knowledge/actions/runs/48627961167) | success | step「mdmark の参照先の commit を取得する」が `scripts/mdmark_ref.sh` で同じ `sha` を出し、`Cache restored from key: mdmark-npx-Linux-node24-307b704…` で復元した。step「層の全件を回す」は 73 秒 |

<!-- /table -->

`cache` のジョブ（`push`・`schedule`）は、マージの後の反映作業 `developのmdmarkのキャッシュの確認` で確認する。

### 結合テストの実行範囲

#### workflow の E2E テスト（TL-6）

<!-- table: {"kind": "data"} -->

| 変更したファイル | 結果 | 実行する結合テスト | 結合テストが無いエントリーポイント |
| --- | --- | --- | --- |
| `.github/workflows/test.yml` | R7（IF-352-1 の `test_file` が指す） | `tests/e2e/workflow/test_test_yml.py`（全件。`STEPS` と既存の 5 件の step の並びに追加した step が加わり、`test_normal_when_cache_restored` の期待値を変える） | - |
| `docs/interface/IF-352-1.yml.yaml` | R7（`test.yml` の設計書。テストのフローを決める） | `tests/e2e/workflow/test_test_yml.py`（同上） | - |
| `docs/layout/LAY-72-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/library/LIB-137-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/CI.mark.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/README.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/requirements.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/tasks.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/テスト結果/20261211041848_d8805da_lint.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/テスト結果/20261211041848_d8805da_全ての文書の検査.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/テスト結果/20261211042857_a644073_lint.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/テスト結果/20261211042857_ebc38e5_全ての文書の検査.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/反映作業/developのmdmarkのキャッシュの確認/dry-run.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/反映作業/developのmdmarkのキャッシュの確認/実行.sh` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/反映作業/developのmdmarkのキャッシュの確認/疎通確認.sh` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/反映作業/developのmdmarkのキャッシュの確認/確認.sh` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/反映作業/index.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/文書.mark.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/要件.mark.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/files.yml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/rule/dev-hook-ci-scope.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `scripts/files.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `scripts/mdmark_ref.sh` | R7（IF-352-1 の `impl_files`。`test.yml` の step「mdmark の参照先の commit を取得する」が呼ぶ） | `tests/e2e/workflow/test_test_yml.py`（同上） | - |
| `docs/pr/660/テスト結果/20261211044233_79d7653_lint.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/660/テスト結果/20261211044233_79d7653_結合テスト.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `tests/e2e/workflow/conftest.py` | R2（結合テストの補助。`test_test_yml.py` だけが使用する。fixture `run_log_reader` を追加） | `tests/e2e/workflow/test_test_yml.py` | - |
| `tests/e2e/workflow/test_test_yml.py` | R2（結合テストのファイル） | `tests/e2e/workflow/test_test_yml.py` | - |

<!-- /table -->

#### 結合テスト（TL-3）

<!-- table: {"kind": "data"} -->

| 変更したファイル | 結果 | 実行する結合テスト | 結合テストが無いエントリーポイント |
| --- | --- | --- | --- |
| `.github/workflows/test.yml` | R7（結合テストは参照しない。`tests/integration/` はスクリプトをテスト用の一時のリポジトリで動かし、リポジトリから読むのは `schemas/`・`docs/template/`・`project-index.yaml`・対応表・`scripts/lint/` と、ノウハウ・IF-137-2 の固定の文書だけ） | - | - |
| `docs/interface/IF-352-1.yml.yaml` | R7（同上） | - | - |
| `docs/layout/LAY-72-1.yaml` | R7（同上） | - | - |
| `docs/library/LIB-137-1.yaml` | R7（同上） | - | - |
| `docs/pr/660/CI.mark.md` | R7（同上） | - | - |
| `docs/pr/660/README.md` | R7（同上） | - | - |
| `docs/pr/660/requirements.yaml` | R7（同上） | - | - |
| `docs/pr/660/tasks.yaml` | R7（同上） | - | - |
| `docs/pr/660/テスト結果/20261211041848_d8805da_lint.log` | R7（同上） | - | - |
| `docs/pr/660/テスト結果/20261211041848_d8805da_全ての文書の検査.log` | R7（同上） | - | - |
| `docs/pr/660/テスト結果/20261211042857_a644073_lint.log` | R7（同上） | - | - |
| `docs/pr/660/テスト結果/20261211042857_ebc38e5_全ての文書の検査.log` | R7（同上） | - | - |
| `docs/pr/660/反映作業/developのmdmarkのキャッシュの確認/dry-run.log` | R7（同上） | - | - |
| `docs/pr/660/反映作業/developのmdmarkのキャッシュの確認/実行.sh` | R7（同上） | - | - |
| `docs/pr/660/反映作業/developのmdmarkのキャッシュの確認/疎通確認.sh` | R7（同上） | - | - |
| `docs/pr/660/反映作業/developのmdmarkのキャッシュの確認/確認.sh` | R7（同上） | - | - |
| `docs/pr/660/反映作業/index.yaml` | R7（同上） | - | - |
| `docs/pr/660/文書.mark.md` | R7（同上） | - | - |
| `docs/pr/660/要件.mark.md` | R7（同上） | - | - |
| `docs/pr/files.yml` | R7（同上） | - | - |
| `docs/rule/dev-hook-ci-scope.yaml` | R7（同上） | - | - |
| `scripts/files.yaml` | R7（同上） | - | - |
| `scripts/mdmark_ref.sh` | R7（同上） | - | - |
| `docs/pr/660/テスト結果/20261211044233_79d7653_lint.log` | R7（同上） | - | - |
| `docs/pr/660/テスト結果/20261211044233_79d7653_結合テスト.log` | R7（同上） | - | - |
| `tests/e2e/workflow/conftest.py` | R7（`tests/integration/` は参照しない。workflow の E2E テストで TL-6 の層） | - | - |
| `tests/e2e/workflow/test_test_yml.py` | R7（`tests/integration/` は参照しない。workflow の E2E テストで TL-6 の層） | - | - |

<!-- /table -->

TL-3 の範囲は空（影響しない）。ランナーでの確認の 2 回の `layer: integration` は、TL-3 の全件が pass した。

### 結合（workflow の E2E テスト・TL-6）

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| `tests/e2e/workflow/test_test_yml.py` | 全実行 | 変更 | ✅ | 5 件 pass（`STEPS` と、`layer: integration` のフローの step の並びに「mdmark の参照先の commit を取得する」「mdmark のキャッシュを復元する」を追加。`test_normal_when_cache_restored` で 2 回の実行の `sha` が一致することを確かめてから、step「mdmark のキャッシュを復元する」のログの `Cache restored from key: mdmark-npx-` を確認する。`conftest.py` に実行のログを返却する fixture `run_log_reader` を追加）<br>`テスト結果/20261211044233_79d7653_結合テスト.log` |

### 単体・lint

- 変更は workflow と文書・反映作業のスクリプトだけで、規約『V字モデル』の対応表で関係する単体テストは無い
- lint の層（TL-1）は違反なし（actionlint・`uses:` のバージョンの確認を含む。[ログ](./テスト結果/20261211041848_d8805da_lint.log)・スクリプトをまとめた後の [ログ](./テスト結果/20261211042857_a644073_lint.log)）
- 結合テスト作成の後の lint も違反なし（[ログ](./テスト結果/20261211044233_79d7653_lint.log)）
- 全ての文書の検査は違反 0 件（[ログ](./テスト結果/20261211041848_d8805da_全ての文書の検査.log)・スクリプトをまとめた後の [ログ](./テスト結果/20261211042857_ebc38e5_全ての文書の検査.log)。LAY-72-1 のファイルの行に `used_by` を記載した違反を [ebc38e5](https://github.com/shuhei1101/knowledge/commit/ebc38e5) で修正した後の実行）。最初の実行で IF-352-1 の全体の流れの線のラベルの `if` の違反が 1 件出たため、[d8805da](https://github.com/shuhei1101/knowledge/commit/d8805da) で修正した
