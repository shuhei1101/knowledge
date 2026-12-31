# AI slop の対応表に、不足する意味の置き換え先と意味ごとの選び方を追加する

## 概要

エージェントが「揃う」「送る」「外す」などの単語を書き込んだとき、プラグイン slop-check の通知から、文の意味に合う置き換え先を選択できるようにする。

## 背景

[Issue #829](https://github.com/shuhei1101/knowledge/issues/829) の要望。
対応表 `docs/word-list/word-list-ai-slop.yaml` の `soroeru`（揃える）は置き換え先が「統一」のみのため、対応表のとおりに置換すると文の意味が変わる。
ai-monitor では、[ai-monitor#3814](https://github.com/shuhei1101/ai-monitor/pull/3814) の一括置換により、意味の通らない記述が 39 ファイル・65 行に残った（[ai-monitor#4339](https://github.com/shuhei1101/ai-monitor/issues/4339)）。
受付の判断（[task-planner のコメント](https://github.com/shuhei1101/knowledge/issues/829#issuecomment-8259947192)）で、[mindstella#996](https://github.com/shuhei1101/mindstella/pull/996) が修正した誤用と対応表を突き合わせ、同じ問題を持つほかの行も対象に加えた。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 対応表・規約・シナリオの計画書 |
| [slop-check](./slop-check.mark.md) | 対応表のコピーの計画書 |
