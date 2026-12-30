# ルール索引の design-schemas/v16.0.2 のエントリから、移行済みのプロジェクトを除外する

## 概要

設計書を移行済みのプロジェクトで起動したセッションに、変更前の設計書のスキーマと規約が案内されないようにする。

## 背景

[Issue #815](https://github.com/shuhei1101/knowledge/issues/815) の要望。
`rules.yaml` の `design-schemas/v16.0.2` を指定する 40 エントリは、`exclude`・`exclude_args` で rule-inject を除外している。
`source` を省略した `write_docs` は `exclude_args` に該当しないため、移行済みの rule-inject にも変更前の文書が案内される。
[rule-inject の PR #300](https://github.com/shuhei1101/rule-inject/pull/300) で、起動したプロジェクトで除外するキー `projects.exclude` が追加された。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理・作業で決める点の決定・変更箇所の由来 |
| [文書](./文書.mark.md) | ルール索引・配信設定・手順書・規約の計画書 |
