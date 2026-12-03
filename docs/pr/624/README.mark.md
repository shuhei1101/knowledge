# テスト実行方法の層に、テストの実行に掛けるメモリと時間の上限の項目を追加する

## 概要

テスト実行方法を記載する人が、手元でテストを実行する層ごとに、掛けるメモリと時間の上限と、上限の中で実行するコマンドを記載できるようにする。

## 背景

[Issue #623](https://github.com/shuhei1101/knowledge/issues/623) の要望。
[shuhei1101/ai-monitor#2646](https://github.com/shuhei1101/ai-monitor/issues/2646) は、テストの実行が端末のメモリを使い切って WSL 全体が止まった事象（[shuhei1101/ai-monitor#2633](https://github.com/shuhei1101/ai-monitor/issues/2633) の結合テストが約 20GB まで膨らんだ）から、どのプロジェクトのテストも上限の中で実行することを求めている。
作業 PR [shuhei1101/ai-monitor#3911](https://github.com/shuhei1101/ai-monitor/pull/3911) で、スキーマの変更先を knowledge にすることをユーザーが決めた（[確認事項](https://github.com/shuhei1101/ai-monitor/pull/3911#discussion_r4793090500)）。
今のスキーマ `schemas/design/test_procedure.schema.yaml` は、結合テストの並列数を求めるメモリ（`parallelism`）を持つが、プロセスのメモリの上限と時間の上限の項目は持たない。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | テスト実行方法のスキーマとテンプレートの計画書 |
