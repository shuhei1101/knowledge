# 表・ボード・グラフ・図・コメントを mdmark の部品で組む決まりを規約に切り出し、画面の .tsx で rule-inject から案内する

## 概要

画面とその部品の `.tsx` を編集する人が、表・ボード・グラフ・図・本文へのコメントを mdmark の部品のカスタム要素で組む決まりを、rule-inject の案内で参照できるようにする。

## 背景

[Issue #630](https://github.com/shuhei1101/knowledge/issues/630) の要望。
aituber の作業 PR（[shuhei1101/aituber#430](https://github.com/shuhei1101/aituber/pull/430)）で、モックの詳細の一覧を生の `<table>` とカードで組み、ユーザーから mdmark のライブラリを使用するよう指摘を受けた（[指摘のコメント](https://github.com/shuhei1101/aituber/pull/430#discussion_r4809099383)）。
決まりは規約『共通コンポーネント規約』（`convention-common-components`）の mdmark の部品の項目にあるが、`rules.yaml` に掲載が無い。
`convention-common-components` は 4KB を超え、規約『ルール索引への登録』の「短い」を満たさないため、そのままでは掲載できない。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 文書の計画書 |
