# 要素が name を持つスキーマの配列に x-key を指定し、入れ子の要素を write_docs で指せるようにする

## 概要

エージェントが、設計書と knowledge 文書の入れ子の要素を、project-index の `write_docs` で名前を指定して編集できるようにする。

## 背景

[#513](https://github.com/shuhei1101/knowledge/issues/513) の要望。
`write_docs` は配列の要素を、スキーマの `x-key` が指すキーの値で指す。
フォルダ構成の `children` とシナリオの `setup` は要素が `name` を持つのに `x-key` を持たないため、「`x-key を持たない配列です`」が返り、YAML の直接編集で回避している。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
