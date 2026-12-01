# 配信元の設定で PR ドキュメント（docs/pr/**）を配信する

## 概要

AI Monitor の作業 PR の本文にある PR ドキュメント・進捗のリンクを、dev-docs の画面で開けるようにする。

## 背景

[Issue #616](https://github.com/shuhei1101/knowledge/issues/616) の要望。
[shuhei1101/ai-monitor#3880](https://github.com/shuhei1101/ai-monitor/pull/3880) で、PR 本文の PR ドキュメントのリンクを、配信している文書では dev-docs の画面にするようになった。
knowledge の配信元の設定は `docs/pr/` を配信していないため、knowledge の作業 PR のリンクは GitHub のファイルのままになる。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 配信元の設定と PR ドキュメントの管理用の YAML の計画書 |
