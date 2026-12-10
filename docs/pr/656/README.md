# 規約『pyproject.toml 標準テンプレート』の dev 依存とコマンドの例の pyright を basedpyright にする

## 概要

規約『pyproject.toml 標準テンプレート』のとおりに dev 依存を入れたリポジトリで、テンプレートの `reportExplicitAny` による `Any` の検知が有効になる。

## 背景

[Issue #655](https://github.com/shuhei1101/knowledge/issues/655) の要望。
テンプレートの `[dependency-groups]` の `dev` と、`command-cheatsheet-01` の dev 依存の追加の例は `pyright` を入れる。
同じテンプレートの `[tool.pyright]` の `reportExplicitAny = "error"` は basedpyright だけが持つ設定で、規約『スタイル』の `any-detection-01` も `Any` を basedpyright の `reportExplicitAny` で検知すると定めている。
契機は [PR #654](https://github.com/shuhei1101/knowledge/pull/654#discussion_r4873747493) の reviewer の対象外の規約逸脱の報告。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 文書（規約）の計画書 |
