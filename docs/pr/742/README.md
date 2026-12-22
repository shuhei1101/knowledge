# 規約『ルール索引への登録』に Bash コマンドの照合を追加し、同じ名前になるモジュール構成の設計書を見分ける方法を規約に追加する

## 概要

ルール索引を編集するエージェントが、Bash コマンドで照合するエントリを規約に従って記載できるようにする。
設計書を参照するエージェントが、同じ名前になるモジュール構成の設計書を見分けられるようにする。

## 背景

[Issue #741](https://github.com/shuhei1101/knowledge/issues/741)（[#737](https://github.com/shuhei1101/knowledge/issues/737)・[#738](https://github.com/shuhei1101/knowledge/issues/738) の束）の要望。
rule-inject は [shuhei1101/rule-inject#272](https://github.com/shuhei1101/rule-inject/pull/272) で、索引にキー `commands` を追加した。規約『ルール索引への登録』にはパスと MCP ツールの決まりのみがある。
モジュール構成の題名は物理ファイルの名前にする決まりで、`service.py` のような同じ名前の設計書が複数になる。見分ける方法は規約に無い。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
