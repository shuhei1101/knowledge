# MCP ツールの引数の説明をインターフェース定義とプロンプトファイルの二重に持たないようにする

## 概要

MCP ツールの引数の説明を、設計書『インターフェース定義』と `kind: mcp` のプロンプトファイルのどちらに持つかを決め、設計書のスキーマとテンプレートを合わせる。

## 背景

[Issue #612](https://github.com/shuhei1101/knowledge/issues/612) の要望。
[PR #609](https://github.com/shuhei1101/knowledge/pull/609) で、MCP ツールの引数の description を `kind: mcp` のプロンプトファイルの `tools.{ツール}.args` に持つようにした。
一方、設計書『インターフェース定義』のスキーマは `entry.kind: mcp_tool` で `request[].description` を必須にしており、同じ説明文を 2 か所に記載することになる。
[shuhei1101/ai-monitor#3185](https://github.com/shuhei1101/ai-monitor/issues/3185) では、ツール 1 つずつのインターフェース定義を作らず、設計の段でプロンプトファイルを記載してレビューする方針（案 C）に決まっている。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 設計書のスキーマとテンプレートの計画書 |
