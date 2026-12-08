# knowledge のスクリプトの型検査を basedpyright にして reportExplicitAny を有効にし、project-index.yaml の行を TypedDict にする

## 概要

knowledge のスクリプト・テスト・slop-check のフックの型検査を basedpyright にして、明示した `Any` を新規のコードから止める。
`project-index.yaml` の `documents[]` の行を `TypedDict` にして、スクリプトが参照するキーを型とモジュール構成に出す。

## 背景

[Issue #642](https://github.com/shuhei1101/knowledge/issues/642) の要望。
規約『スタイル』（`python-core-style` の `any-detection-01`・`any-detection-02`）は、basedpyright の `reportExplicitAny` で型引数の中を含む `Any` を検知し、既存の違反をベースラインに記録して段階的に修正すると定める。
knowledge 自身のスクリプトは pyright（strict）で検査していて、[#635](https://github.com/shuhei1101/knowledge/issues/635) の点検（作業 PR [#638](https://github.com/shuhei1101/knowledge/pull/638)）でこの規約に沿っていないことが分かった。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望と終了の条件 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | 型検査器の切り替え、`documents[]` の行の型、JSON Schema のノードの `Any` の扱いの計画書 |
| [slop-check](./slop-check.mark.md) | 型検査の対象に含まれる slop-check のフックの計画書 |
