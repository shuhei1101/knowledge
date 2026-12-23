# テスト実行方法 TL-3 の run_runner と test.yml で、実行する結合テストのパスを指定できるようにする

## 概要

開発者が、判定した実行範囲の結合テストのみを、GitHub Actions のランナーで実行できるようにする。

## 背景

[Issue #767](https://github.com/shuhei1101/knowledge/issues/767) の要望。
判定フローチャート『結合テストの実行範囲』は、`location` が `runner` の層で `run_runner` に実行する結合テストのパスを並べると定めている。
[PR #404](https://github.com/shuhei1101/knowledge/pull/404) が追加した `test.yml` と `run_runner` は層の全件のみを実行し、[PR #415](https://github.com/shuhei1101/knowledge/pull/415) が追加した判定フローチャートと食い違っている。
[PR #763](https://github.com/shuhei1101/knowledge/pull/763) は、実行範囲の 4 ファイルを手元で実行した。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [CI](./CI.mark.md) | サブシステム「CI」の計画書 |
