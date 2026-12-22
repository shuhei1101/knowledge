# rules.yaml の write_docs のエントリから MindStella のワークスペースを除外し、小さい修正では書き込みを止めない

## 概要

MindStella のワークスペースへ資料を書き込むエージェントが、関係の無い knowledge の規約の参照を求められずに書き込めるようになり、既存文書の小さい修正でも書き込みを止められなくなる。

## 背景

[Issue #677](https://github.com/shuhei1101/knowledge/issues/677) の要望。
MindStella のワークスペースへの `write_docs` が、knowledge・AI Monitor の文書向けの規約の参照を求められて止まり、合わせて約 4 万文字を参照した（[shuhei1101/rule-inject#248](https://github.com/shuhei1101/rule-inject/issues/248)）。
rule-inject は [shuhei1101/rule-inject#250](https://github.com/shuhei1101/rule-inject/pull/250) で除外の条件 `exclude_args` を追加し、`v0.3.0` で配布した。
AI Monitor の `rules.global.yaml` への適用は [shuhei1101/ai-monitor#3989](https://github.com/shuhei1101/ai-monitor/issues/3989) が扱う。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 文書（ルール索引・規約・使い方）の計画書 |
| [反映作業](./反映作業/index.yaml) | マージの前に、ホームに登録された rule-inject を更新する作業 |
