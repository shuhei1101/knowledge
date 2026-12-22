# workflow の E2E テストで GitHub Actions の完了を待つ間隔を 30 秒にし、gh run watch の間隔を追加したスキーマのタグを作成する

## 概要

knowledge の記載を参照して作成したコマンドとテストが、30 秒以上の間隔で GitHub Actions の完了を待つ状態にする。

## 背景

[#755](https://github.com/shuhei1101/knowledge/issues/755) の要望。
GitHub REST API の 1 時間 5,000 回の上限を全リポジトリ・全エージェントで共有しており、2026-12-22 に上限に達して AI Monitor のモニターが停止した。
規約・テンプレート・スキーマ・テスト実行方法の `gh run watch` は [5a57fd2](https://github.com/shuhei1101/knowledge/commit/5a57fd2763ea3ab5f186c1f88ae5582171c6a0ea) が `--interval 30` を追加して解消済みで、E2E テストの待ち間隔と、スキーマのタグが残っている。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [CI](./CI.mark.md) | サブシステム「CI」の計画書 |
