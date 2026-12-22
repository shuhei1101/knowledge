# 非機能要件とアーキテクチャ図のスキーマに、要素ごとの test_file のマーカー（x-test-file）を追加する

## 概要

設計書の検証が、非機能要件とアーキテクチャ図の要素ごとに持つテストファイルを検証対象として認識できるように、スキーマへマーカーを追加する。

## 背景

[#749](https://github.com/shuhei1101/knowledge/issues/749) の要望。
claude-balancer の非機能要件とアーキテクチャ図が実在しないテストを指した状態が、設計書の検証で検出されずに残っていた（[claude-balancer#433](https://github.com/shuhei1101/claude-balancer/issues/433)・[claude-balancer#435](https://github.com/shuhei1101/claude-balancer/issues/435)）。
2 つのスキーマは `test_file` を配列の要素ごとに持つが、検証対象を示す `x-test-file` を持たない。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
