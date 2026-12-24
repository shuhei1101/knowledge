# 画面設計のスキーマに、最大の長さを持たない `overflow` を違反にする検査を追加する

## 概要

画面設計のスキーマが、最大の長さも上限が無い値の区分も持たない `overflow`（`elements[].overflow`）を違反にする。

## 背景

[Issue #793](https://github.com/shuhei1101/knowledge/issues/793) の要望。
`overflow.max_length` を記載する条件は `x-rules` にのみあり、最大の長さが分からない `overflow` を記載した設計書も検査に通る。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 文書の計画書 |
