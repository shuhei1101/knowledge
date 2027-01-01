# 規約 cache-01 の uv の依存のキャッシュを、.venv から uv のキャッシュのみに変更する

## 概要

規約『Git フックと CI で動かすもの』の `cache-01` を、`uv.lock` を持つ依存について uv のキャッシュのみをキャッシュし、`.venv` は毎回 `uv sync` で作成するルールに変更する。

## 背景

[Issue #835](https://github.com/shuhei1101/knowledge/issues/835) の要望。
`cache-01` は [PR #667](https://github.com/shuhei1101/knowledge/pull/667) で、`.venv` と uv のキャッシュの重複をなくすために `.venv` のみをキャッシュするルールになった。
その際の記録に、uv のキャッシュのみにする案との比較は無い。
[shuhei1101/aituber#979](https://github.com/shuhei1101/aituber/pull/979) の測定で、uv のキャッシュを復元した後の `uv sync` は 1 秒で完了した。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 規約 `cache-01` とインターフェース定義の記載例 2 を変更する計画書 |
