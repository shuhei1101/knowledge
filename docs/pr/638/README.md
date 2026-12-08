# 拡張しにくい構造・設計書と実装のずれ・規約の違反を点検し、改善の Issue を起票する

## 概要

knowledge の設計書とコードを、1 件追加するたびに触る場所の数・設計書と実装のずれ・適用される規約への違反の観点で点検し、同じ原因ごとに改善の Issue を起票する。

## 背景

[Issue #635](https://github.com/shuhei1101/knowledge/issues/635) の要望。
aituber では、エフェクトを 1 件追加するたびに 6 か所を手で合わせる構造で、引数を `dict[str, Any]` で受けて関数の中に既定値を直書きしていたため、定義と実装のずれが型にもモジュール構成にも現れなかった（[shuhei1101/aituber#482](https://github.com/shuhei1101/aituber/issues/482)）。
各 PR は変更の中では正しくても、次の 1 件を追加するときに触る場所の数と規約への適合は横断的に見ないと分からないため、knowledge も同じ状態になっていないかを点検する。
規約が案内されない問題と、既定値の直書き・`Any` を規約と lint で止める決まりは [#634](https://github.com/shuhei1101/knowledge/issues/634)（作業 PR [#636](https://github.com/shuhei1101/knowledge/pull/636)）で扱った。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [点検結果](./点検結果.mark.md) | 観点ごとの所見と起票した Issue |
