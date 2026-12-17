# slop-check

## 現状

<!-- table: {"kind": "data"} -->

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [plugins/slop-check/hooks/post-tool-use/slop_check.py](https://github.com/shuhei1101/knowledge/blob/af5e3fd/plugins/slop-check/hooks/post-tool-use/slop_check.py) | PostToolUse のフック | `pyrightconfig.json` の `include` に入り、Python 3.12 の実行環境で検査される |
| 設定 | [plugins/slop-check/ruff.toml](https://github.com/shuhei1101/knowledge/blob/af5e3fd/plugins/slop-check/ruff.toml) | フックの ruff の設定 | 直下の `ruff.toml` を `extend` で引き継ぐ |
| 設計書 | [MOD-148-1](id:MOD-148-1) | フックのモジュール構成 | 振る舞いが変わらないため変更しない |

<!-- /table -->

## 変更方針

<!-- table: {"kind": "data"} -->

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| 値の閉じた分岐 | フックで取りうる値が決まっている引数・戻り値を `Literal` にし、分岐を `match` と `assert_never` で網羅する（Python 3.12 で使用できる `typing` の機能だけを使用する） | 標準ライブラリだけで動く形を変えない |
| 型検査・lint の違反 | 直下の設定の変更で出た違反は、`.basedpyright/baseline.json` と `plugins/slop-check/ruff.toml` の `per-file-ignores` に記録する | フックの振る舞いと標準ライブラリだけで動く形を変えない |

<!-- /table -->
