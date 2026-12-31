# AI slop の対応表の「外す」「外れる」に、違反・漏れ・選択の解除などの置き換え先を追加する

## 概要

エージェントが「外す」「外れる」を書き込んだとき、プラグイン slop-check の通知から、文の意味に合う置き換え先を選択できるようにする。

## 背景

[Issue #831](https://github.com/shuhei1101/knowledge/issues/831) の要望。
対応表 `docs/word-list/word-list-ai-slop.yaml` の `hazusu` は「外れる」も検出するが、規約への違反と、一覧からの漏れを表す場合の案内が無い。
ai-monitor では、[ai-monitor#3814](https://github.com/shuhei1101/ai-monitor/pull/3814) の一括置換により、「規約から外れている」が「解除されている規約」になるなど、意味の通らない記述が 33 ファイル・64 行に残った（[ai-monitor#4342](https://github.com/shuhei1101/ai-monitor/issues/4342)）。
受付の判断（[task-planner のコメント](https://github.com/shuhei1101/knowledge/issues/831#issuecomment-8261881602)）で、チェックボックスの選択を外す意味と、同じ置換が原因の規約の誤用も対象に加えた。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 対応表・規約の計画書 |
| [slop-check](./slop-check.mark.md) | 対応表のコピーの計画書 |
