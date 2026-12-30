# モジュール構成の設計書を廃止し、設計書のスキーマを design-schemas/v17.0.0 へ変更する

## 概要

設計・実装・レビューの担当が、モジュール構成の設計書を作成・参照せずに、変更後の工程で knowledge を開発できるようになる。

## 背景

[#814](https://github.com/shuhei1101/knowledge/issues/814) の要望。
実装ファイルと 1 対 1 のモジュール構成は、作成・レビュー・参照の無駄が大きいと利用者が指摘している。

[#802](https://github.com/shuhei1101/knowledge/issues/802) で規約とスキーマを変更し、knowledge 自身の設計書は、試行の完了まで変更前のタグに固定した。
試行（[rule-inject#293](https://github.com/shuhei1101/rule-inject/issues/293)）は完了し、機能単位の設計書も利用者の判断（[#819](https://github.com/shuhei1101/knowledge/issues/819)）により廃止する。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 設計書・配信設定・ルール索引の計画書 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | 理由・制約をコメントへ移すスクリプトの計画書 |
| [slop-check](./slop-check.mark.md) | 理由・制約をコメントへ移すフックの計画書 |
