# 設計書のスキーマの description を 2 文以内にし、文章の書き方のエントリに書き込みのツールを追加し、図の種類を dev-docs の定義と照合するテストを追加する

## 概要

develop で fail している設計書のスキーマの description を 2 文以内にし、規約『文章の書き方』を案内する書き込みのツールを見直し、設計書の図のノードと線の種類が dev-docs の定義とずれたらテストで検知できるようにする。

## 背景

束の親 [Issue #648](https://github.com/shuhei1101/knowledge/issues/648) の要望で、子 Issue [#646](https://github.com/shuhei1101/knowledge/issues/646)・[#647](https://github.com/shuhei1101/knowledge/issues/647)・[#645](https://github.com/shuhei1101/knowledge/issues/645) を 1 つの作業 PR で行う。
#646・#647 は作業 PR [#644](https://github.com/shuhei1101/knowledge/pull/644) で、#645 は dev-docs の作業 PR [shuhei1101/dev-docs#388](https://github.com/shuhei1101/dev-docs/pull/388) で見つかった。
#647 の前提の束 [#643](https://github.com/shuhei1101/knowledge/issues/643) と、#645 の前提の shuhei1101/dev-docs#388 はどちらも develop に入っている。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 子 Issue ごとの要望と終了の条件 |
| [文書](./文書.mark.md) | スキーマの description・`rules.yaml` の `tools`・図の種類の照合のテスト・dev-docs の固定 commit の文書の計画書 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | Markdown のテンプレートの生成の dev-docs の固定 commit と、description の文の数の検査の計画書 |
| [CI](./CI.mark.md) | テストの全件実行のワークフローの dev-docs の固定 commit の計画書 |
