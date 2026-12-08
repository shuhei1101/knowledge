# 案内されないルールを仕分けて rules.yaml に登録し、既定値の直書きと Any の禁止を規約と lint の設定で定める

## 概要

設計書（モジュール構成など）とコードを記載するエージェントが、その言語・対象に該当する規約の本文を rule-inject の案内で参照するようになり、関数の中の既定値の直書きと `Any` を規約と lint で止められるようになる。

## 背景

[Issue #634](https://github.com/shuhei1101/knowledge/issues/634) の要望。
`docs/rule/` の規約 225 件のうち 152 件は `rules.yaml` にエントリが無く、alias-inject の名前と概要が添えられるだけで本文が参照されない。
aituber では型ヒントの規約が案内されないまま `dict[str, Any]` の引数の中で `.get("delay_ms") or 200` と既定値を直書きし、モジュール構成とずれた（[shuhei1101/aituber#482](https://github.com/shuhei1101/aituber/issues/482)）。
[#546](https://github.com/shuhei1101/knowledge/issues/546) で規約全件の索引とエイリアスを補強し、`rules.yaml` に掲載する基準（規約『ルール索引への登録』）を定めた。この作業はその基準で、残っている未登録の 152 件を仕分ける。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 文書（規約・索引）の計画書 |
