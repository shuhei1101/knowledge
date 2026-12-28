# project-index の待ちの設定キーの変更に、検査と変換の制限時間の設計書を合わせる

## 概要

project-index の待ちの設定キーの変更に合わせて、検査・変換スクリプトの制限時間に関する記載を更新し、書き込みの期限から導いた決定値を再確認する。

## 背景

[Issue #812](https://github.com/shuhei1101/knowledge/issues/812) の要望。
[project-index の PR #461](https://github.com/shuhei1101/project-index/pull/461) で、端末の設定の待ちの上限が `timeouts` にまとまり、文書の MCP の書き込みの期限が 32 秒から 60 秒になった。
knowledge の設定のコメントと設計書には、旧キー名と変更前の期限が残っている。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | 記載の変更と決定値の再確認の計画書 |
