# 規約 cache-01 に uv が入れた Python をキャッシュするジョブは UV_PYTHON_PREFERENCE: only-managed を指定する決まりを加える

## 概要

規約『Git フックと CI で動かすもの』の `cache-01` に従って uv が入れた Python をキャッシュする workflow が、キャッシュを保存できるようにする。

## 背景

[Issue #664](https://github.com/shuhei1101/knowledge/issues/664) の要望。
[#663](https://github.com/shuhei1101/knowledge/pull/663)（起点 [Issue #661](https://github.com/shuhei1101/knowledge/issues/661)）で、既定の `UV_PYTHON_PREFERENCE`（`managed`）ではランナーのイメージに同じバージョンの Python があると uv が Python を入れず、`~/.local/share/uv/python` が作られずに `actions/cache` の Post の step が `Path Validation Error` でキャッシュを保存しないこと（[実行 48625551902](https://github.com/shuhei1101/knowledge/actions/runs/48625551902)）と、ジョブの `env` に `UV_PYTHON_PREFERENCE: only-managed` を指定すると保存・復元できること（[実行 48641021756](https://github.com/shuhei1101/knowledge/actions/runs/48641021756)・[48641156061](https://github.com/shuhei1101/knowledge/actions/runs/48641156061)）が分かった。
#663 は knowledge の `test.yml` だけを修正し、規約 [Git フックと CI で動かすもの](https://github.com/shuhei1101/knowledge/blob/aba7af4/docs/rule/dev-hook-ci-scope.yaml) の `cache-01` は「uv が入れた Python のフォルダも `actions/cache` でキャッシュする」とだけ記載している。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 規約 `cache-01` を修正する計画書 |
