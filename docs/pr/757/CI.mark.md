# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| テスト | [tests/e2e/workflow/conftest.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/conftest.py) | workflow の E2E テストで共通に使用する fixture | `_POLL_SEC` は計算値 19 秒で、`gh run watch` の `--interval` と待ち直しの `sleep` に使用する。更新対象 |
| テスト | [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | テスト全件実行のワークフローの E2E テスト | `conftest.py` の fixture を使用する。変更しない |
| スキーマ | [schemas/design/test_procedure.schema.yaml](https://github.com/shuhei1101/knowledge/blob/develop/schemas/design/test_procedure.schema.yaml) | テスト実行方法のスキーマ | `examples` の `run_runner` は `--interval 30` を持つ。最新のタグ `design-schemas/v14.2.0` には入っていない |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| 待ち間隔 | `_POLL_SEC` を固定値 30 にする | ユーザーが指示した下限の 30 秒が、上限から導いた約 19 秒を上回るため、下限の値を採用する。規約・テスト実行方法の `--interval 30` と同じ値になる |
| 導出のコメント | 30 秒の根拠と、上限に収まる計算を記載する | 1 つの待ちは 1 時間に 3600 ÷ 30 × 3 = 360 回。同時に 7 つ待っても 2520 回で、5000 ×（1 − 0.2）= 4000 回に収まる |
| 導出にのみ使用する定数 | `_RATE_LIMIT_PER_HOUR`・`_SAFETY_RATIO`・`_CONCURRENT_WATCHERS`・`_CALLS_PER_POLL` と `import math` を削除する | 固定値にすると参照が無くなる |
| 待ちの上限 | `_WATCH_SEC` は変更しない | 45 分に対して 30 秒の間隔は十分に短い |
| テスト実行方法 | TL-6 の `duration` を実測に合わせ、約 10 分・5 件に修正する | 記載は約 4 分・4 件のままで、テストの追加後の値と合わない |
| スキーマのタグ | マージの後に、最新のタグのパッチを上げた `design-schemas/v*` のタグを作成する | `examples` の文言のみの変更で、検査の結果を変えない。[反映作業](./反映作業/index.yaml) に記載する |

## テスト結果

### 単体

なし（変更したコードは E2E テストの fixture の定数のみで、規約『V字モデル』の対応表で関係する単体テストが無い）

lint は違反 0 件、全文書の検査（`scripts/check_all.py`）は 463 件で違反 0 件・警告 0 件だった（`テスト結果/20261223015232_fb16ca1_lint.log`）。

### 結合テストの実行範囲

| 変更したファイル | 結果 | 実行する結合テスト | 結合テストが無いエントリーポイント |
| --- | --- | --- | --- |
| `docs/pr/757/CI.mark.md` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/README.md` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/requirements.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/tasks.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/テスト結果/20261223012933_4bb60b2_lint.log` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/テスト結果/20261223013722_d249072_lint.log` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/テスト結果/20261223015232_d249072_結合テスト.log` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/テスト結果/20261223015232_fb16ca1_lint.log` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/反映作業/index.yaml` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/反映作業/設計書のスキーマのタグの作成/common.sh` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/反映作業/設計書のスキーマのタグの作成/dry-run.log` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/反映作業/設計書のスキーマのタグの作成/切り戻し.sh` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/反映作業/設計書のスキーマのタグの作成/実行.sh` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/反映作業/設計書のスキーマのタグの作成/疎通確認.sh` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/反映作業/設計書のスキーマのタグの作成/確認.sh` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/757/要件.mark.md` | R7（参照する結合テストが無い） | - | - |
| `docs/pr/files.yml` | R7（参照する結合テストが無い） | - | - |
| `docs/test-procedure/TP-72-1.yaml` | R7（参照する結合テストが無い） | - | - |
| `tests/e2e/workflow/conftest.py` | R7（`tests/integration/` は参照しない。TL-6 の `tests/e2e/workflow/test_test_yml.py` で確認する） | - | - |

結合テストの層（TL-3）の実行範囲は空のため、実行しない（関係する結合テストが無い）。
変更した fixture は、TL-6 の `tests/e2e/workflow/test_test_yml.py` の全件を実行して確認する。

### 結合（workflow の E2E テスト・TL-6）

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | 全実行 | 実行のみ | ✓ | 5 テスト pass（10 分 19 秒）<br>`テスト結果/20261223015232_d249072_結合テスト.log` |

所要時間は、[#658](https://github.com/shuhei1101/knowledge/pull/658) の作業中に測った全 pass の 2 回（間隔 30 秒で 9 分 33 秒、19 秒で 10 分 23 秒）と同程度で、30 秒への変更による明らかな増加は無い。
