# 文書の書き込みの検査で、文書 1 件ごとに配信元の全ての文書を読み込み直さないようにする

## 概要

書き込みの検査 `knowledge-checks` の文書 1 件の検査の時間を配信元の文書の数に比例させず、エージェントが複数の文書を 1 回の `write_docs` で時間の上限を超えずに書き込めるようにする。

## 背景

[Issue #672](https://github.com/shuhei1101/knowledge/issues/672) の要望。
`write_docs` で knowledge のノウハウ 5 件を 1 回で書き込むと、`WriteDeadlineExceededError` で失敗する。
`check_document` は呼ばれるたびに `build_id_index` と `build_name_index` で配信元の全ての文書（約 675 件）を ruamel の round-trip で読み込み、文書 1 件の検査に約 6.8 秒かかる。
読み込みを除くと、1 件の検査は textlint・markdownlint を含めて 1 秒ほど。
回避として 1 回の書き込みを 1〜2 件に分けている（コミット [44cadeb](https://github.com/shuhei1101/knowledge/commit/44cadeb)・[a454f99](https://github.com/shuhei1101/knowledge/commit/a454f99)・[e0bd367](https://github.com/shuhei1101/knowledge/commit/e0bd367)）。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | 文書の違反の検査の索引の作り方の計画書 |
