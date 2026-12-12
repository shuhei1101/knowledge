# テンプレート『アーキテクチャ図』『設定』とロガーの規約に、アプリのログ・トレースの OTLP での送出の前提を記載する

## 概要

プロジェクトの土台を作る人が、アプリのログ・トレースを observability（OTLP のエンドポイント）へ送出する前提を、アーキテクチャ図の外部システム連携・設定のキー・言語ごとのロガーの初期化として、knowledge のテンプレートと規約から記載できるようになる。

## 背景

[Issue #670](https://github.com/shuhei1101/knowledge/issues/670) の要望。
[shuhei1101/ai-monitor#2125](https://github.com/shuhei1101/ai-monitor/issues/2125) で、AI Monitor が監視するプロジェクトのアプリのログ・トレースを observability へ送信する前提を、planner『初期構築』とテンプレートに持たせる（AI Monitor 側の作業 PR は [shuhei1101/ai-monitor#3982](https://github.com/shuhei1101/ai-monitor/pull/3982) で、この修正を含む knowledge のリリースのタグを待つ）。
今のテンプレート『アーキテクチャ図』（`template-architecture`）・『設定』（`template-config`）には OTLP のエンドポイントと送信先のキーの記載方法が無く、規約『JSON Lines 構造化ログ』（`python-shared-logger`）は FastAPI 組み込みの OpenTelemetry を環境変数 `FASTAPI_OTEL_AUTO_CONFIGURE` で有効にする決まり（[#100](https://github.com/shuhei1101/knowledge/pull/100) で追加）だけで、設定の送信先のキーを参照する初期化が無い。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 文書（設計書のスキーマ・テンプレート・ログの規約）の計画書 |
| [反映作業](./反映作業/index.yaml) | 設計書のスキーマのタグの作成 |
