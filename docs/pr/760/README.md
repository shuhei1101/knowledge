# `gh run watch` が途中で停止しても、`run_runner` の記載例と workflow の規約が実行の終了まで待機を再開してから結果を取得する

## 概要

knowledge の記載を参照して作成したコマンドとテストが、`gh run watch` の停止後も、実行の終了を確認してから結果を取得する状態にする。

## 背景

[#758](https://github.com/shuhei1101/knowledge/issues/758) の要望。
`gh run watch` は、GitHub API の一時的なエラーで実行の終了前に停止することがある。
`run_runner` の記載例と規約の手順は終了を確認しないため、workflow が正常でも終了コード 1 で終わり、完全なログを取得できない。
observability では `run_runner` の実行で 2 件発生し、[shuhei1101/observability#166](https://github.com/shuhei1101/observability/pull/166) で修正した。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
