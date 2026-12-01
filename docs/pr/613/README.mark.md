# ネットミームにプロンプトテンプレートと同じタグの軸を付けられるように、配信元 knowledge-memes の決まりと検査を見直す

## 概要

ネットミームに aituber のプロンプトテンプレートと同じタグの軸（`use:`・`element:`・`character:`・`scene:`・`topic:`）を付けられるようにし、既存のネットミームのタグを見直した決まりに合わせる。

## 背景

[Issue #610](https://github.com/shuhei1101/knowledge/issues/610) の要望。
[shuhei1101/aituber#351](https://github.com/shuhei1101/aituber/issues/351#issuecomment-7286757478) で、プロンプトテンプレートとネットミームに同じタグの軸を付け、1 回の検索で一緒に出すことになった。
配信元 `knowledge-memes` は `topic:` を作品のタグと内容の分類のタグに使用し、検査 `meme-checks` がこれを検査するため、軸の `topic:`（主題）と衝突する。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 配信元の決まり・スキーマ・ネットミーム・シナリオ・スキルの計画書 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | 検査 `meme-checks` の計画書 |
