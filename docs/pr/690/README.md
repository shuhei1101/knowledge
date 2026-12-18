# 文書・項目の名前と workflow の step 名に残る「の」の連続を、参照元と一緒に文体のルールに合わせて改名する

## 概要

文書・項目の名前と `.github/workflows` の step 名に残る「の」の連続を、規約『文章の書き方』の文体ルール 2・4・5 に合わせて改名し、参照元を同じ作業で合わせる。

## 背景

[Issue #688](https://github.com/shuhei1101/knowledge/issues/688) の要望。
[PR #685](https://github.com/shuhei1101/knowledge/pull/685)（起点 [#680](https://github.com/shuhei1101/knowledge/issues/680)）は既存の文章の本文のみを書き換え、ほかの文書から参照される名前（『』の名前・`#…[…]` のパス・`aliases`・インターフェース定義と照合される workflow の step 名）を残した。
このため、本文は「文体ルールのコピー」、項目名は「文体のルールのコピー」のように、本文と名前で表記がずれる。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 設計書・規約などの文書の名前と参照元の計画書 |
| [CI](./CI.mark.md) | workflow の step 名の計画書 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | 改名した名前を参照するスクリプト・テストのコメントと期待値の計画書 |
| [slop-check](./slop-check.mark.md) | 改名した名前を参照するプラグイン slop-check のフックのコメントの計画書 |
