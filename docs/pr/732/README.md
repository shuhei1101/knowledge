# ルール索引（rule_index）のエントリを project-index の write_docs・delete_docs で直コミットできるようにする

## 概要

エージェントが、ルール索引（`rules.yaml`）のエントリの書き換えと削除を、`write_docs`・`delete_docs` の 1 回の呼び出しで develop へ直コミットできるようにする。

## 背景

[Issue #730](https://github.com/shuhei1101/knowledge/issues/730) の要望。
[shuhei1101/rule-inject#197](https://github.com/shuhei1101/rule-inject/issues/197) で、ルール索引エントリの直コミットは project-index の `commit` で提供すると決まり、索引を持つリポジトリごとの設定が必要になった。
knowledge は [#717](https://github.com/shuhei1101/knowledge/pull/717) で索引の配信と検査を追加済みで、直コミットの許可のみが無い。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
