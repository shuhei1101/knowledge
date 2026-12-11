# build_markdown_templates.py の表のキーのマーカーの行の自前の削除を、dev-docs の table_key_markers の指定へ置き換える

## 概要

Markdown のテンプレートの生成が、表のキーのマーカーの行（`<!-- dev-docs-table: ... -->`）を自前で削除する代わりに、dev-docs の描画の文脈 `RenderContext` の `table_key_markers=False` で出力させないようにする。

## 背景

[Issue #668](https://github.com/shuhei1101/knowledge/issues/668) の要望。
自前の削除は [Issue #574](https://github.com/shuhei1101/knowledge/issues/574) で追加した。
dev-docs の [Issue shuhei1101/dev-docs#425](https://github.com/shuhei1101/dev-docs/issues/425) / [PR shuhei1101/dev-docs#426](https://github.com/shuhei1101/dev-docs/pull/426) で `RenderContext` に `table_key_markers`（既定 `True`）が追加され、develop に入った（merge commit [d3e851a](https://github.com/shuhei1101/dev-docs/commit/d3e851ae4a23d97723e3c1026a9634c117a7a9e7)）。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | Markdown のテンプレートの生成の置き換えと dev-docs の固定 commit の計画書 |
| [CI](./CI.mark.md) | テストの全件実行のワークフローの dev-docs の固定 commit の計画書 |
