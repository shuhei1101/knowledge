# エージェントの定義のスキーマ固有の識別子のキー name を、共通のキーと重ならない名前へ改名する

## 概要

エージェントの識別子を持つエージェントの定義の設計書を、project-index の `write_docs` の `op: create` で作成できるようになる。

## 背景

[Issue #627](https://github.com/shuhei1101/knowledge/issues/627) の要望。
エージェントの定義のスキーマ（`schemas/design/agent.schema.yaml`）は、論理名の `title` と、エージェントの識別子のスキーマ固有のキー `name` を持つ。
project-index の `write_docs` は共通のキー `name` を論理名の列（`title`）へ変換するため、`op: create` でスキーマ固有の `name` を記載できない（[shuhei1101/ai-monitor#3915](https://github.com/shuhei1101/ai-monitor/issues/3915)）。
修正する場所の案のうち、knowledge のスキーマでキーを改名する案に決定している（[shuhei1101/ai-monitor#3926](https://github.com/shuhei1101/ai-monitor/pull/3926)）。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 文書（エージェントの定義のスキーマ・テンプレート）の計画書 |
| [反映作業](./反映作業/index.yaml) | 設計書のスキーマのタグの作成・各プロジェクトへの移行の Issue の起票 |
