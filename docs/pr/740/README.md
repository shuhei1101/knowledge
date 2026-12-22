# mdmark の参照を v0.16.0 のタグに固定し、mdmark v0.16.0 の配布物へ追従する

## 概要

knowledge の検査と配信が使用する mdmark を v0.16.0 のタグに固定し、mdmark v0.16.0 の配布物へ追従する。

## 背景

[Issue #736](https://github.com/shuhei1101/knowledge/issues/736) の要望。
knowledge は [#442](https://github.com/shuhei1101/knowledge/pull/442) から mdmark を develop の最新で参照している。
[shuhei1101/mdmark#942](https://github.com/shuhei1101/mdmark/issues/942) で、develop の変更による予告の無い破損を防ぐため、mdmark を使用するリポジトリはタグで読み込む方針になった。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | サブシステム「検査と変換のスクリプト」の計画書 |
| [CI](./CI.mark.md) | サブシステム「CI」の計画書 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
