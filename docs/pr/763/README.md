# 書き込みの検査 knowledge-checks を、1 回の書き込みの複数文書をまとめて 1 回で検査する validators[].input: documents に対応させる

## 概要

エージェントが 1 回の `write_docs` で複数の knowledge の文書を書き込むときに、書き込みの検査 `knowledge-checks` を全文書で 1 回のみ起動し、検査の待ち時間を短くする。

## 背景

[Issue #674](https://github.com/shuhei1101/knowledge/issues/674) の要望。
今の `knowledge-checks` は書き込む文書ごとに起動し、起動のたびに uv・Python・lint の CLI の起動と索引の読み込みを繰り返す。
[Issue #672](https://github.com/shuhei1101/knowledge/issues/672) の修正（[PR #673](https://github.com/shuhei1101/knowledge/pull/673)）で索引のキャッシュを追加し、時間の上限を超える不具合は解消したが、起動回数は文書の数のまま残っている。
project-index は [PR #376](https://github.com/shuhei1101/project-index/pull/376) で、複数の文書を 1 回の起動へまとめる `validators[].input: documents` を追加し、v0.3.0 でリリースした。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | 文書の違反検査の入出力と、まとめた検査の計画書 |
| [文書](./文書.mark.md) | 配信設定 `project-index.yaml` の計画書 |
