# 規約 cache-01 の setup-uv の enable-cache と .venv のキャッシュの重なりをなくす

## 概要

規約『Git フックと CI で動かすもの』の `cache-01` を、uv の依存のキャッシュを `.venv` と uv のキャッシュのどちらか一方だけにする決まりに修正する。

## 背景

[#666](https://github.com/shuhei1101/knowledge/issues/666) の要望。
`cache-01` は astral-sh/setup-uv の `enable-cache: true` と `.venv` の actions/cache の両方を求めている。
`.venv` を復元できた実行では `uv sync` を飛ばすため、uv のキャッシュは使用されず復元の時間だけかかる（[shuhei1101/aituber の実行](https://github.com/shuhei1101/aituber/actions/runs/48696806809) で 121 MB の復元に約 4 秒）。
setup-uv のキーは `.venv` のキーと同時に変わるため、`.venv` を復元できない実行でも uv のキャッシュは復元されない。
両方の指定は [#658](https://github.com/shuhei1101/knowledge/pull/658) で入った。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 規約 `cache-01` とインターフェース定義の記載例 2 を修正する計画書 |
