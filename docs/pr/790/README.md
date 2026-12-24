# 画面設計スキーマの required_label の説明を、規約『必須フィールド表示』に合わせる

## 概要

画面設計のスキーマとテンプレートにある要否の表示（`elements[].required_label`）の説明を、必須の要素のみに `*` を出す規約に合わせる。

## 背景

[Issue #789](https://github.com/shuhei1101/knowledge/issues/789) の要望。
説明は「`※必須` / `※任意` の出し方。」で、規約『必須フィールド表示』（`react-component-required-mark`）と食い違っている。
[#676](https://github.com/shuhei1101/knowledge/pull/676) が規約を `withAsterisk` に変更した際、スキーマの説明は変更していない。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 文書の計画書 |
