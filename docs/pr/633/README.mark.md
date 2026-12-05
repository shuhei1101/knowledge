# 画面設計のスキーマの長い値の扱いに、決めた行数で折りたたんで続きを表示で開く collapse を追加し、詳細の値の既定にする

## 概要

画面を設計する人が、長い文言を項目ごとに決めた行数で折りたたみ、「続きを表示」で全文を開く扱いを画面設計に記載でき、詳細の値と詳細の画面を持たない一覧ではそれを既定として選べるようになる。

## 背景

[Issue #632](https://github.com/shuhei1101/knowledge/issues/632) の要望。
[shuhei1101/aituber#430](https://github.com/shuhei1101/aituber/pull/430) のモック（ライブラリの演出のテンプレート・ネットミームの詳細のペイン）で、長い文言を行数で折りたたんで開く扱いを求める指摘を受けた（[指摘](https://github.com/shuhei1101/aituber/pull/430#discussion_r4809435164)）。
画面設計のスキーマ（`schemas/design/screen.schema.yaml`）の `overflow.type` は `wrap`・`truncate`・`scroll` だけで（[#571](https://github.com/shuhei1101/knowledge/pull/571)・[#585](https://github.com/shuhei1101/knowledge/pull/585) で追加）、規約『レイアウト』（`ui-layout`）の `pitfall-text-code-05` の既定にも、折りたたんで開く扱いが無い。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 文書（画面設計のスキーマ・テンプレート・規約『レイアウト』）の計画書 |
| [反映作業](./反映作業/index.yaml) | 設計書のスキーマのタグの作成 |
