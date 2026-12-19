# 文体のルール 2・4・5（「の」の連続・複合名詞）を全文書の検査の textlint で検出する

## 概要

規約『文章の書き方』の文体のルール 2・4・5（「の」の連続・複合名詞）の違反を、全文書の検査と書き込みの検査の textlint で検出する。

## 背景

[Issue #687](https://github.com/shuhei1101/knowledge/issues/687) の要望。
[PR #685](https://github.com/shuhei1101/knowledge/pull/685) で文体の 5 ルールを追加したが、ルール 1 の口語の単語は対応表『AI slop の単語の対応表』の照合で通知される一方、ルール 2・4・5 を機械的に検出する仕組みが無い。
textlint の `no-doubled-joshi` は `strict` を指定しておらず、連体化の「の」の連続を検出しない（`textlint-rule-no-doubled-joshi` は `strict: false` で連体化の「の」を除く）。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | textlint の設定と独自ルールの計画書 |
| [文書](./文書.mark.md) | 規約・設計書と、検出で違反になる既存の文書の計画書 |
