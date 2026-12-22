# フォルダ構成の設計書 LAY-72-1 に、作業 PR の実測ログのフォルダのエントリを追加する

## 概要

フォルダ構成の設計書 `LAY-72-1` に実測ログのフォルダ `docs/pr/{pr}/実測/` のエントリを追加し、AI Monitor の設計書検証で出る `LAY-72-1` の違反を 0 件にする。

## 背景

[#770](https://github.com/shuhei1101/knowledge/issues/770) の要望。
PR [#753](https://github.com/shuhei1101/knowledge/pull/753) が `LAY-72-1` をファイル構成に合わせた後に、PR [#763](https://github.com/shuhei1101/knowledge/pull/763) が `docs/pr/763/実測/` のログを追加したため、該当するエントリが無い。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
