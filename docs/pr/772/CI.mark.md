# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/develop/.github/workflows/test.yml) | 選んだ層の全件をランナーで実行する workflow | 更新対象。`workflow_dispatch` の入力は `layer` のみで、結合テストは `pytest tests/integration` に固定されている |
| ドキュメント | [docs/interface/IF-352-1.yml.yaml](https://docs.shuhdev.com/knowledge/docs/interface/IF-352-1.yml.yaml?rev=develop) | `test.yml` のインターフェース定義 | 更新対象 |
| ドキュメント | [docs/scenario/SC-352-1.yaml](https://docs.shuhdev.com/knowledge/docs/scenario/SC-352-1.yaml?rev=develop) | `run_runner` を実行する単一ユースケースのシナリオ | 更新対象。名前・概要・成功時の保証が全件の実行を前提にしている |
| ドキュメント | [docs/test-procedure/TP-72-1.yaml](https://docs.shuhdev.com/knowledge/docs/test-procedure/TP-72-1.yaml?rev=develop) | テスト実行方法 | 更新対象。TL-3 の `run_runner` は `-f layer=integration` のみを指定する |
| ドキュメント | [docs/flowchart/flowchart-integration-test-scope.yaml](https://docs.shuhdev.com/knowledge/docs/flowchart/flowchart-integration-test-scope.yaml?rev=develop) | 判定フローチャート『結合テストの実行範囲』 | 変更しない。`runner` の層は `run_runner` に `{結合テストのパス}` を並べると定めている |
| スキーマ | [schemas/design/test_procedure.schema.yaml](https://github.com/shuhei1101/knowledge/blob/develop/schemas/design/test_procedure.schema.yaml) | テスト実行方法のスキーマ | 変更しない。結合テストの層は、workflow の入力に `{結合テストのパス}` を指定し、省略時は全件を実行すると定めている |
| テスト | [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | `test.yml` の E2E テスト（TL-6） | 更新対象 |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| 入力 | `workflow_dispatch` に、任意の文字列の入力 `paths` を追加する。ファイルかフォルダを空白で区切って並べる | 名前と書式は、同じ入力を持つ project-index・rule-inject の `test.yml` に合わせる |
| 省略時の動作 | `paths` が空か空白のみの場合は、今までどおり `tests/integration` の全件を実行する | 今の起動方法をそのまま使用できる |
| 値の検証 | 次のどちらかに該当する場合は、テストを実行せず、理由と値を同じ行に持つ文を `test.log` と標準出力に出して失敗で終わる。`layer` が `integration` 以外、パスが IF-352-1 の「パスの検証」の正規表現に一致しない（別の層・`..`・使用できない文字を含む） | 値は `env` で受け取り、`run:` に直接展開しない。一致しないパスは全て出す |
| 実在しないパス | workflow では検証せず、pytest のエラー（終了コード 4）で失敗にする | pytest がパスをログに出す |
| ランナーの準備 | `layer: integration` の step を、パスの指定によらず全て動かす | 必要な道具はテストのファイルごとに異なり、対応を workflow に持たせない |
| `concurrency` | 変更しない。同じブランチ・同じ層の実行は、パスが異なっても先の実行を取り消す | 同じブランチの結合テストは 1 つずつ実行する |
| step の名前 | 「層の全件を回す」を「層のテストを回す」に改名する | 名前を参照する IF-352-1・LIB-574-1・E2E テストも合わせる |
| 設計書の名前 | IF-352-1 を「テスト実行のワークフロー」、SC-352-1 を「開発者がランナーでテストを実行する」に改名し、今の名前を `aliases` に追加する | 参照する文書は [requirements.yaml](./requirements.yaml) の更新ドキュメントに記載した |
| `run_runner` | TL-3 に `-f paths="{結合テストのパス}"` を追加する。全件を実行する場合は空にする | TL-2 は変更しない |
| テスト | パスを指定した正常系と、結合テスト層以外のパス・単体テスト層でのパス指定の異常系を追加する。正常系は、ファイルごとの結果の行が指定したファイルのみであることを確認する | 既存のテストは step の名前のみを変更する |
| キャッシュ | `cache` ジョブは変更しない | `test.yml` の変更でキャッシュのキーが変わるが、develop への push で起動する `cache` ジョブが作り直すため、反映作業は無い |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| 単一ユースケース設計 | `51efd39..8f1a341` | SC-352-1 と目次 |
| 単一ユースケース設計 | `8f1a341..112556e` | レビューの指摘の修正 |
| インターフェース定義設計 | `112556e..ec70353` | IF-352-1 と、名前・説明を参照する文書 |

## テスト結果

lint は違反 0 件、全文書の検査（`scripts/check_all.py`）は 463 件で違反 0 件・警告 0 件だった（`テスト結果/20261223084321_ba018d3_lint.log`）。
E2E テストの追加後も、lint は違反 0 件だった（`テスト結果/20261223084656_b5c43a6_lint.log`）。
所要時間の更新後も、lint と全文書の検査は違反 0 件だった（`テスト結果/20261223090454_1dc3875_lint.log`）。

### ランナーでの確認

規約『Git フックと CI で動かすもの』の「ランナーで動いたことを確認してからマージする」のとおり、作業ブランチの `test.yml` をランナーで動かす。

| 起動 | 実行 | 結論 | 確認したこと |
| --- | --- | --- | --- |
| `layer: integration` と `paths`（2 ファイル）。TL-3 の `run_runner` で起動 | [51200206157](https://github.com/shuhei1101/knowledge/actions/runs/51200206157) | success | 結果の行は指定した 2 ファイルのみで、7 件 pass。`run_runner` の終了コードは 0 |
| `layer: integration`（全件）。TL-3 の `run_runner` で `{結合テストのパス}` を空にして起動 | [51201649070](https://github.com/shuhei1101/knowledge/actions/runs/51201649070) | success | 116 件 pass・skip 0 件。`run_runner` の終了コードは 0（`テスト結果/20261223090454_701eadf_結合テスト.log`） |
| `layer: unit`（全件）。TL-2 の `run_runner` で起動 | [51201648884](https://github.com/shuhei1101/knowledge/actions/runs/51201648884) | success | 496 件と、Python 3.12 の 63 件が pass・skip 0 件（`テスト結果/20261223090454_701eadf_単体テスト.log`） |

### 単体

新規・変更は無し（変更は workflow・E2E テスト・文書のみで、規約『V字モデル』の対応表で関係する単体テストが無い）

### 結合テストの実行範囲

#### 結合テスト（バック）（TL-3）

| 変更したファイル | 結果 | 実行する結合テスト | 結合テストが無いエントリーポイント |
| --- | --- | --- | --- |
| `.github/workflows/test.yml` | R7（`tests/integration/` は参照しない。TL-6 で確認する） | - | - |
| `docs/architecture/ARCH-72-1.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/interface/IF-352-1.yml.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/interface/index.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/layout/LAY-72-1.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/library/LIB-137-1.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/library/LIB-574-1.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/nonfunctional/NFR-72-1.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/772/CI.mark.md` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/772/README.md` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/772/requirements.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/772/tasks.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/772/テスト結果/20261223084321_ba018d3_lint.log` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/772/テスト結果/20261223084656_b5c43a6_lint.log` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/772/テスト結果/20261223090454_1dc3875_lint.log` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/772/テスト結果/20261223090454_701eadf_単体テスト.log` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/772/テスト結果/20261223090454_701eadf_結合テスト.log` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/772/要件.mark.md` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/files.yml` | R7（参照する結合テストが無い） | - | - |
| `docs/scenario/SC-352-1.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/scenario/index.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/test-procedure/TP-72-1.yaml` | R7（参照する結合テストが無い） | - | - |
| `files.yaml` | R7（参照する結合テストが無い） | - | - |
| `scripts/files.yaml` | R7（参照する結合テストが無い） | - | - |
| `tests/e2e/workflow/test_test_yml.py` | R7（`tests/integration/` は参照しない。TL-6 で確認する） | - | - |
| `tests/files.yaml` | R7（参照する結合テストが無い） | - | - |

実行範囲は空のため、実行しない（関係する結合テストが無い）。

#### E2E テスト（TL-6）

| 変更したファイル | 結果 | 実行する結合テスト | 結合テストが無いエントリーポイント |
| --- | --- | --- | --- |
| `.github/workflows/test.yml` | R7（IF-352-1 の `test_file` が指す） | `tests/e2e/workflow/test_test_yml.py`（全件。既存の 5 件は変更した step を全て通り、パス指定の 3 件を新規作成する） | - |
| `docs/architecture/ARCH-72-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/interface/IF-352-1.yml.yaml` | R7（`test.yml` の設計書。テストのフローを決める） | `tests/e2e/workflow/test_test_yml.py`（同上） | - |
| `docs/interface/index.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/layout/LAY-72-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/library/LIB-137-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/library/LIB-574-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/nonfunctional/NFR-72-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/772/CI.mark.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/772/README.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/772/requirements.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/772/tasks.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/772/テスト結果/20261223084321_ba018d3_lint.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/772/テスト結果/20261223084656_b5c43a6_lint.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/772/テスト結果/20261223090454_1dc3875_lint.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/772/テスト結果/20261223090454_701eadf_単体テスト.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/772/テスト結果/20261223090454_701eadf_結合テスト.log` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/772/要件.mark.md` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/pr/files.yml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/scenario/SC-352-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/scenario/index.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `docs/test-procedure/TP-72-1.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `files.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `scripts/files.yaml` | R7（workflow の E2E テストは参照しない） | - | - |
| `tests/e2e/workflow/test_test_yml.py` | R2 | `tests/e2e/workflow/test_test_yml.py` | - |
| `tests/files.yaml` | R7（workflow の E2E テストは参照しない） | - | - |

### 結合

E2E テスト（TL-6）を全件実行し、8 件 pass（13 分 17 秒）。検証用のブランチは全て削除された。

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | `test_normal_when_paths_specified` | 新規 | ✓ | `テスト結果/20261223090454_701eadf_結合テスト.log` |
| [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | `test_error_when_path_outside_layer` | 新規 | ✓ | 同じログ |
| [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | `test_error_when_paths_with_unit` | 新規 | ✓ | 同じログ |
| [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | 既存の 5 件 | 変更 | ✓ | step 名の変更のみ。同じログ |
