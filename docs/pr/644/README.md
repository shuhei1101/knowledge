# コードブロックの判定・slop-check の照合の対象・変換の出さないキー・x-diagram の語彙を 1 か所の定義にまとめ、ずれをテストで検知する

## 概要

knowledge のスクリプトとプラグイン slop-check が別々に持っていた定義（コードブロックの判定・照合の対象のツール・変換の出さないキー・図の種類の語彙）を 1 か所にまとめるか、相手とのずれをテストで検知できるようにする。

## 背景

束の親 [Issue #643](https://github.com/shuhei1101/knowledge/issues/643) の要望で、子 Issue [#639](https://github.com/shuhei1101/knowledge/issues/639)・[#640](https://github.com/shuhei1101/knowledge/issues/640)・[#641](https://github.com/shuhei1101/knowledge/issues/641)・[#637](https://github.com/shuhei1101/knowledge/issues/637) を 1 つの作業 PR で行う。
#639・#640・#641 は [#635](https://github.com/shuhei1101/knowledge/issues/635) の点検（作業 PR [#638](https://github.com/shuhei1101/knowledge/pull/638)）で、#637 は dev-docs の作業 PR [shuhei1101/dev-docs#387](https://github.com/shuhei1101/dev-docs/pull/387) の設計で見つかった。
どれも、同じ事柄の定義が複数の場所（スクリプト・設計書・他のリポジトリ）に分かれ、片方を修正したときのずれを検知する仕組みが無い。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 子 Issue ごとの要望と終了の条件 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | コードブロックの判定の共通化と、変換の出さないキーの計画書 |
| [slop-check](./slop-check.mark.md) | 照合の対象のツールの決め方の計画書 |
| [文書](./文書.mark.md) | メタスキーマの図の種類の語彙と照合のテスト、`rules.yaml` のツール名の計画書 |
