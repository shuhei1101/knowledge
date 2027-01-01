# 変更したワークフローの上限と E2E テストの待ちの処理を、GitHub Actions のランナーで確認する

## 概要

テスト実行のワークフローの `integration` 層と、`tests/e2e/workflow/` の全件をランナーで実行し、変更後の上限と待ちの処理で成功することを確認する。

## 背景

[Issue #810](https://github.com/shuhei1101/knowledge/issues/810) の要望。
[PR #808](https://github.com/shuhei1101/knowledge/pull/808) で `pages.yml`・`test.yml` の上限と E2E テストの待ちの処理を変更したが、ランナーでの確認の一部を期限（2027-01-01）の後に残した。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 確認対象と完了条件 |
| [CI](./CI.mark.md) | 確認方法と実行結果 |
