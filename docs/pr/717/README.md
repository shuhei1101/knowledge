# project-index.yaml でルール索引を配信し、索引のエントリの検査を validators に追加する

## 概要

エージェントが `write_docs` でルール索引（`rules.yaml`）を編集する際に、検査に合格したエントリのみが書き込まれるようにする。

## 背景

[Issue #565](https://github.com/shuhei1101/knowledge/issues/565) の要望。
rule-inject が、索引のエントリ 1 件を検査するコマンド `rule-inject-validate-entry` と索引のスキーマを出した（[shuhei1101/rule-inject#213](https://github.com/shuhei1101/rule-inject/pull/213)）。
knowledge の `project-index.yaml` は `rules.yaml` をリポジトリ直下のファイルとしてのみ配信しており、エントリの単位で検索・検査できない。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
