# project-index.yaml の設計書 5 種類の行にタグの対応付けを追加し、付けたタグで検索できるようにする

## 概要

エージェントが、シナリオなどの設計書を、文書に付けたタグで検索できるようにする。

## 背景

[Issue #764](https://github.com/shuhei1101/knowledge/issues/764) の要望。
配信設定 `project-index.yaml` の設計書 5 種類の行に、タグの対応付けが無い。
シナリオのタグはオブジェクトのまま索引に入り、タグ名で絞ると 0 件になる。
[PR #763](https://github.com/shuhei1101/knowledge/pull/763) の作業中に見つかった。
規約などの種類は [PR #140](https://github.com/shuhei1101/knowledge/pull/140)、インターフェース定義などの種類は [PR #728](https://github.com/shuhei1101/knowledge/pull/728) で、同じ対応付けを追加済みである。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
