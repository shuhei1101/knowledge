# basedpyright のベースラインに残ったテストコードの明示の Any と型の警告を修正する

## 概要

テストコードの明示の `Any` と型の警告を修正し、basedpyright のベースラインから `tests/` の違反を除く。

## 背景

[Issue #651](https://github.com/shuhei1101/knowledge/issues/651) の要望。
作業 PR [#650](https://github.com/shuhei1101/knowledge/pull/650) で型検査器を basedpyright に切り替えて `reportExplicitAny` を有効にし、既存の違反を `.basedpyright/baseline.json` に記録した。
規約『スタイル』（`python-core-style` の `any-detection-02`）のとおり、ベースラインに残った違反を段階的に修正する。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望と終了の条件 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | テストコードの型の置き換えとベースラインの書き出しの計画書 |
