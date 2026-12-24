# 画面設計のスキーマに、`required: true` でない要素の `required_label` を違反にする検査を追加する

## 概要

画面設計のスキーマが、`required: true` でない要素に記載した要否の表示（`elements[].required_label`）を違反にする。

## 背景

[Issue #791](https://github.com/shuhei1101/knowledge/issues/791) の要望。
[#790](https://github.com/shuhei1101/knowledge/pull/790) が `required_label` を `required: true` の要素のみに記載する決まりを `x-rules` に追加したが、任意の要素に記載した設計書も検査に通る。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 文書の計画書 |
