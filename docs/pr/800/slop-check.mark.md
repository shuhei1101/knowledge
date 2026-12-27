# slop-check

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| ドキュメント | [docs/scenario/SC-685-1.yaml](https://docs.shuhdev.com/knowledge/docs/scenario/SC-685-1.yaml?rev=develop) | エージェントがセッション開始時に文体ルールを注入される | 削除対象 |
| ドキュメント | [docs/interface/IF-685-1.py.yaml](https://docs.shuhdev.com/knowledge/docs/interface/IF-685-1.py.yaml?rev=develop) | 文体ルールの注入 | 削除対象 |
| ドキュメント | [docs/module/MOD-685-1.py.yaml](https://docs.shuhdev.com/knowledge/docs/module/MOD-685-1.py.yaml?rev=develop) | `inject_style_rules.py` | 削除対象 |
| ドキュメント | [docs/module/MOD-148-1.yaml](https://docs.shuhdev.com/knowledge/docs/module/MOD-148-1.yaml?rev=develop) | slop-check のフック | 更新対象。`SessionStart のフック` の項目を持つ |
| ドキュメント | [docs/scenario/SC-148-1.yaml](https://docs.shuhdev.com/knowledge/docs/scenario/SC-148-1.yaml?rev=develop) | 書き込んだ中身の単語の通知 | 変更しない |
| 実装 | [plugins/slop-check/hooks/session-start/inject_style_rules.py](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/session-start/inject_style_rules.py) | 注入フックの本体 | 削除対象 |
| 実装 | [plugins/slop-check/hooks/session-start/writing-style-rules.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/session-start/writing-style-rules.json) | 文体ルールのコピー | 削除対象 |
| 実装 | [plugins/slop-check/hooks/hooks.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/hooks.json) | フックの登録 | `SessionStart` を削除する |
| 実装 | [plugins/slop-check/ruff.toml](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/ruff.toml) | フックの lint 設定 | `hooks/session-start/*.py` の行を削除する |
| テスト | [tests/unit/slop-check/test_inject_style_rules.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/unit/slop-check/test_inject_style_rules.py) | 注入フックの単体テスト | 削除対象 |
| テスト | [tests/integration/slop-check/test_style_rules.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/integration/slop-check/test_style_rules.py) | 注入フックの結合テスト | 削除対象 |
| テスト | [tests/integration/slop-check/conftest.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/integration/slop-check/conftest.py) | 結合テストの共通部品 | 注入のみで使用する部品を削除する |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| 設計書 | SC-685-1・IF-685-1・MOD-685-1 を削除し、MOD-148-1 から SessionStart の項目を削除する | - |
| フック | `hooks/session-start/` をフォルダごと削除し、`hooks.json` から `SessionStart` のキーを削除する | `PostToolUse` の登録は一字一句変更しない |
| プラグイン説明 | `plugin.json` と `marketplace.json` の説明から、文体ルールの注入の記載を削除する | - |
| 開発設定 | `pytest.ini`・`ruff.toml`・`pyrightconfig.json` から、`session-start` のパスと `inject_style_rules` を削除する | `ruff.toml` の `build_style_rules` も同時に削除する |
| テスト | 注入の単体テスト・結合テストを削除する | 照合のテストは変更しない |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| 単一ユースケース設計 | `00e8dae..cb4f1e2` | - |
| インターフェース定義設計 | `cb4f1e2..e7f0998` | - |
| モジュール構成設計 | `e7f0998..76343ec` | - |

## テスト結果

### 単体

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| [tests/unit/slop-check/test_inject_style_rules.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/unit/slop-check/test_inject_style_rules.py) | 全実行 | 削除 | - | 注入フックの削除に合わせた |
| [tests/unit/slop-check/test_slop_check.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/unit/slop-check/test_slop_check.py)（Python 3.12） | 全実行 | 実行のみ | ✓ | 54 テスト pass（ランナー）<br>`テスト結果/20261228013906_8422e83_単体テスト.log` |

結合テストの実行範囲は、[検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) に記載する。

### 結合

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| [tests/integration/slop-check/test_slop_check.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/integration/slop-check/test_slop_check.py) | 全実行 | 実行のみ | ✓ | 16 テスト pass（ランナー）<br>`テスト結果/20261228015212_ed5686b_結合テスト.log` |
| [tests/integration/slop-check/test_style_rules.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/integration/slop-check/test_style_rules.py) | 全実行 | 削除 | - | 注入フックの削除に合わせた |

### フックの登録の確認

| 確認対象 | 結果 | 補足 |
| --- | --- | --- |
| SessionStart の注入 | ✓ 登録・実行されない | develop では 634 字の注入を観測した。作業ブランチでは SessionStart の出力が 0 行だった<br>`テスト結果/20261228013906_8422e83_フックの登録.log` |
| PostToolUse の登録 | ✓ 残っている | 同上。通知の動作は、結合テストの `test_slop_check.py` の全合格で確認した |
| 必読資料との比較 | ✓ 欠落は無い | `A-178` は、文体の指定を出力スタイルへ移し、対応表による書き込み後の通知を残す構成を推奨している。`D-196` は、5 ルールの注入の削除を採用している。差分は注入のみを削除しており、通知の登録・照合スクリプト・対応表のコピーに変更は無い |
