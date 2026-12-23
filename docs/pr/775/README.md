# 手順書スキーマで Markdown を持つキーに contentMediaType: text/markdown を指定し、design-schemas のタグを作成する

## 概要

手順書（`kind: guide`）の Markdown の本文を、`write_docs` と利用側の lint で mdmark の点検の対象にする。

## 背景

[Issue #774](https://github.com/shuhei1101/knowledge/issues/774) の要望。依頼元は [shuhei1101/gui-support#311](https://github.com/shuhei1101/gui-support/issues/311) の受付判断。
gui-support の `lint` 層は、スキーマで `contentMediaType: text/markdown` を持つキーの値を mdmark の `check` で点検する。
[schemas/guide.schema.yaml](https://github.com/shuhei1101/knowledge/blob/17418de/schemas/guide.schema.yaml) の本文のキーは `type: string` のみを持ち、点検の対象にならない。
同じ指定は [#187](https://github.com/shuhei1101/knowledge/issues/187)・[#197](https://github.com/shuhei1101/knowledge/issues/197) で `knowledge-common.schema.yaml` の `$defs/item.body` と `design/common.schema.yaml` の `$defs/markdown` に追加済み。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 文書の計画書 |
