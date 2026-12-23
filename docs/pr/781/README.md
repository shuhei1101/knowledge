# MCP のプロンプトファイル（kind: mcp）で、オブジェクト引数の入れ子項目の説明を記載できるようにする

## 概要

MCP サーバーの開発者が、オブジェクト・オブジェクト配列を受け取る引数の入れ子項目の説明を、`kind: mcp` のプロンプトファイルに記載できるようになる。

## 背景

[Issue #780](https://github.com/shuhei1101/knowledge/issues/780) の要望。起点は [shuhei1101/ai-monitor#4125](https://github.com/shuhei1101/ai-monitor/pull/4125) で、`ai-monitor-tools` の 11 の引数が入れ子項目を持ち、35 件の項目に説明がある。
[schemas/prompt.schema.yaml](https://github.com/shuhei1101/knowledge/blob/d1327f8/schemas/prompt.schema.yaml) の `args.{引数}` は `texts` のみを持つため、入れ子項目の説明がコードに残り、説明文を MCP ごとに 1 つの YAML で管理する決定（[#608](https://github.com/shuhei1101/knowledge/issues/608)）を満たせない。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 文書の計画書 |
