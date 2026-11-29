# エージェントフローのスキーマの工程の単位の種類に per_section を追加する

## 概要

エージェントフローの工程の単位の種類（`steps[].unit`）に、セクションごとに 1 件の `per_section` を記載できるようになる。

## 背景

[Issue #606](https://github.com/shuhei1101/knowledge/issues/606) の要望。
aituber の台本作成で、セグメントの工程をセクションごとの単位にする（[shuhei1101/aituber#334](https://github.com/shuhei1101/aituber/pull/334)、aituber の DATA-164-4 の `flow.steps[].unit`）。
今のスキーマ（`schemas/design/agent_flow.schema.yaml`）の `unit` は `single`・`per_script` だけを持つ（[#567](https://github.com/shuhei1101/knowledge/pull/567) で追加）。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 文書（エージェントフローのスキーマ・テンプレート）の計画書 |
| [反映作業](./反映作業/index.yaml) | 設計書のスキーマのタグの作成 |
