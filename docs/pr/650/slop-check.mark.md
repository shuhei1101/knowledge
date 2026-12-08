# slop-check

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 設計書 | [MOD-148-1](id:MOD-148-1) | フックのフォルダを pyright の対象に加え、pyright の `executionEnvironments` で `pythonVersion` を 3.12 にすると記載している | 型検査器の名前を修正する |
| 実装 | [plugins/slop-check/hooks/post-tool-use/](https://github.com/shuhei1101/knowledge/tree/1625950ec04eaaeaf14f4f4d4a1ee7b51004fdf9/plugins/slop-check/hooks/post-tool-use) | `pyrightconfig.json` の `include` に含まれるフックのスクリプト | `Any` を使用していない |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| 型検査 | `pyrightconfig.json` の slop-check の実行環境（`pythonVersion: 3.12`）を残したまま basedpyright で検査する。basedpyright で出る違反はベースラインに記録する | フックのコードは変更しない |
| モジュール構成 | MOD-148-1 の型検査器の名前を basedpyright にする | - |

## テスト結果

なし
