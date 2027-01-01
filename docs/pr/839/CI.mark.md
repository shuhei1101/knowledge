# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/develop/.github/workflows/test.yml) | `test`・`cache` を 20 分で打ち切る | 失敗した場合の修正対象 |
| テスト | [tests/e2e/workflow/](https://github.com/shuhei1101/knowledge/tree/develop/tests/e2e/workflow) | 実行の完了を 25 分まで待つ | 失敗した場合の修正対象 |
| ドキュメント | [テスト実行方法](https://docs.shuhdev.com/knowledge/docs/test-procedure/TP-72-1.yaml?rev=develop) | TL-3 の `run_runner` と TL-6 の `run_all` | 変更しない |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| `integration` 層 | develop の先頭で TL-3 の `run_runner` を `paths` を空にして実行する | 要望が全件の実行のため、結合テストの実行範囲で絞らない |
| `tests/e2e/workflow/` | develop の先頭で TL-6 の `run_all` を実行する | - |
| 失敗した場合 | 原因を調べ、`test.yml` かテストを修正して再実行する | 成功した場合は、実装とテストを変更しない |

## テスト結果

develop の `eefe905f`（`524baa1` を含む）で実行し、どちらも成功した。
実装とテストは変更していない。

### 単体

変更したファイルは PR ドキュメントのみで、規約『V字モデル』の対応表に該当する単体テストは無いため、実行していない。

### 結合テストの実行範囲

| 変更したファイル | 結果 | 実行する結合テスト | 結合テストが無いエントリーポイント |
| --- | --- | --- | --- |
| `docs/pr/839/CI.mark.md` | R7 | - | - |
| `docs/pr/839/README.md` | R7 | - | - |
| `docs/pr/839/requirements.yaml` | R7 | - | - |
| `docs/pr/839/tasks.yaml` | R7 | - | - |
| `docs/pr/839/テスト結果/20270102002541_eefe905_E2Eテスト.log` | R7 | - | - |
| `docs/pr/839/テスト結果/20270102002544_eefe905_結合テスト.log` | R7 | - | - |
| `docs/pr/839/テスト結果/20270102004013_eefe905_lint.log` | R7 | - | - |
| `docs/pr/839/要件.mark.md` | R7 | - | - |
| `docs/pr/files.yml` | R7 | - | - |

変更したファイルを参照する結合テストは無い（影響しない）。
次の全件の実行は、変更の影響の確認ではなく、要望の確認対象として実施した。

### 結合

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| `tests/integration/` | 全実行 | 実行のみ | ✓ | 119 テスト pass・実行全体で 140 秒（上限 20 分）<br>[実行](https://github.com/shuhei1101/knowledge/actions/runs/53158513012)<br>`テスト結果/20270102002544_eefe905_結合テスト.log` |

### E2E

`tests/e2e/workflow/test_test_yml.py` の全 8 件が pass した（773 秒。`テスト結果/20270102002541_eefe905_E2Eテスト.log`）。
異常系のテストは、ワークフローの実行が失敗で終わることを期待値にする。

| メソッド | 変更種別 | 結果 | 起動した実行と結論 |
| --- | --- | --- | --- |
| `test_normal` | 実行のみ | ✓ | [success](https://github.com/shuhei1101/knowledge/actions/runs/53158515587) |
| `test_normal_when_integration` | 実行のみ | ✓ | [success](https://github.com/shuhei1101/knowledge/actions/runs/53158601286) |
| `test_normal_when_cache_restored` | 実行のみ | ✓ | [success（1 回目）](https://github.com/shuhei1101/knowledge/actions/runs/53158979278)・[success（2 回目）](https://github.com/shuhei1101/knowledge/actions/runs/53159304873) |
| `test_normal_when_paths_specified` | 実行のみ | ✓ | [success](https://github.com/shuhei1101/knowledge/actions/runs/53159583986) |
| `test_error_when_tests_fail` | 実行のみ | ✓ | [failure](https://github.com/shuhei1101/knowledge/actions/runs/53159677503) |
| `test_error_when_setup_fails` | 実行のみ | ✓ | [failure](https://github.com/shuhei1101/knowledge/actions/runs/53159769951) |
| `test_error_when_path_outside_layer` | 実行のみ | ✓ | [failure](https://github.com/shuhei1101/knowledge/actions/runs/53159855497) |
| `test_error_when_paths_with_unit` | 実行のみ | ✓ | [failure](https://github.com/shuhei1101/knowledge/actions/runs/53159944388) |

### lint

TL-1 の全件で違反なし（`テスト結果/20270102004013_eefe905_lint.log`）。
