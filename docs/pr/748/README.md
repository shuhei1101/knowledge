# 設計書のフォルダにある目次 README.mark.md を廃止し、生成手順と関連する記載を削除する

## 概要

`docs/` 直下と設計書の種類別フォルダにある目次 `README.mark.md` を廃止し、開発コマンド・フォルダ構成・配信設定の記載を合わせる。

## 背景

[Issue #745](https://github.com/shuhei1101/knowledge/issues/745) の要望。
開発コマンド『ビルド・生成』の手順 5 を実行すると、目次 `README.mark.md` が更新されずに削除される。
AI Monitor の README 生成は、[ai-monitor PR #3732](https://github.com/shuhei1101/ai-monitor/pull/3732) から、公開文書を直下に持たないフォルダの README を削除する。
knowledge で目次を持つフォルダには、公開文書が無い。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
| [反映作業](./反映作業/index.yaml) | スキーマのタグの作成と、端末設定の修正 |
