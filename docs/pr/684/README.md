# basedpyright の減ったのに更新していないベースラインを、書き出して比べる手順で失敗させる

## 概要

規約『スタイル』と knowledge の設計書の、basedpyright のベースラインの検査の記載を、basedpyright の挙動で満たせる手順に修正する。

## 背景

[Issue #683](https://github.com/shuhei1101/knowledge/issues/683) の要望。
basedpyright 1.40.2 の `--baselinemode=lock` は、違反が減ったのに更新していないベースラインでの終了コードが実行の方式（`--threads` の有無）で変わるため、規約の記載どおりに実行しても規約の意図どおりに止まらないことがある。
[shuhei1101/media-transcript#21](https://github.com/shuhei1101/media-transcript/pull/21#discussion_r4963523985) の reviewer の指摘で見つかった。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 規約・設計書の計画書 |
