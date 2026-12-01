# aituber へ移したネットミームと aituber 専用のノウハウを knowledge から削除する

## 概要

aituber の配信元へ移したネットミーム一式と aituber 専用のノウハウを knowledge から削除し、設計書・ガイド・管理用の YAML から移したものの記載を削除する。

## 背景

[Issue #614](https://github.com/shuhei1101/knowledge/issues/614) の要望。
ネットミーム一式と、台本・演出・キャラクターのセリフのノウハウは aituber だけが使用する。
[shuhei1101/aituber#360](https://github.com/shuhei1101/aituber/issues/360) で aituber の配信元へ移して端末の設定も切り替えたため、knowledge に残ると原本が 2 つになる。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | ネットミームの配信元・スキル・ノウハウ・設計書・ガイドの計画書 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | 全ての文書の検査とテストからネットミームの配信元を除外する計画書 |
