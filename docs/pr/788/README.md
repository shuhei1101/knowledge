# 押せる要素のカーソルを pointer にする決まりと、設定漏れの検査を規約に追加する

## 概要

画面を作る人とエージェントが、押せる要素のカーソルを漏れなく `pointer` に設定できるようにする。

## 背景

[Issue #787](https://github.com/shuhei1101/knowledge/issues/787) の要望。
ai-monitor の画面で、タブ・ボタン・ボタン型のリンクにマウスを重ねても `pointer` にならず、押せる要素だと分かりにくいという報告があった（[shuhei1101/ai-monitor#4165](https://github.com/shuhei1101/ai-monitor/issues/4165)）。
原因は Mantine のテーマに `cursorType` の指定が無いことで、規約にもカーソルの決まりが無い。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
