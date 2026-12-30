# 使用されなくなったモジュール構成の観点のタグと配信設定の行を削除する

## 概要

レビューの観点と配信の設定から、モジュール構成の設計書の廃止で使用されなくなったタグと行を削除する。

## 背景

[#823](https://github.com/shuhei1101/knowledge/issues/823) の要望。
[#822](https://github.com/shuhei1101/knowledge/pull/822) は、AI Monitor が使用していたタグと `id: module` の行を残した。
[ai-monitor#4294](https://github.com/shuhei1101/ai-monitor/pull/4294) が観点の取得と判別方法を変更したため、削除できる状態になった。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | チェックシートと配信設定の計画書 |
