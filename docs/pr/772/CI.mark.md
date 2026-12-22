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

### 単体

なし（変更は workflow・E2E テスト・文書のみで、規約『V字モデル』の対応表で関係する単体テストが無い）

### 結合

未実施（`run_runner` は、`test.yml` に入力 `paths` を追加した後にランナーで実行して確認する）
