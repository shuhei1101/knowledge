# 規約『スタイル』の ty の扱いを ty 1.x の現状で見直し、ツール構成の表とテンプレートを更新する

## 概要

Python の規約を参照するエージェントが、ty を使用するか・どう扱うかを、見直しの条件が過ぎたままの記述ではなく今の決定で判断できるようになる。

## 背景

[Issue #653](https://github.com/shuhei1101/knowledge/issues/653) の要望。
規約『スタイル』（`python-core-style`）のツール構成の表の ty の行は「型チェック（試験的に並行して実行。1.0 になったら見直す）」のままで、ty は既に 1.3.0 になっている。
dev-docs の PoC（[shuhei1101/dev-docs#401](https://github.com/shuhei1101/dev-docs/pull/401)）では、basedpyright が通るコードに ty 1.3.0 の `ty check` が error 33 件・warning 6 件を出した。
契機は [shuhei1101/dev-docs#400](https://github.com/shuhei1101/dev-docs/pull/400#discussion_r4842459788) の reviewer の対象外の規約逸脱の報告。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 文書（規約）の計画書 |
