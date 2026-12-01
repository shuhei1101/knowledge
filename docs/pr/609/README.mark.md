# MCP の instructions・ツールと引数の description を MCP ごとに 1 つの YAML に持つ雛形と規約を追加する

## 概要

MCP のサーバー 1 つの instructions・ツールごとの description・引数ごとの description を、knowledge の雛形とスキーマに沿った 1 つの YAML で持てるようにする。

## 背景

[Issue #608](https://github.com/shuhei1101/knowledge/issues/608) の要望。
MCP を持つ 10 のリポジトリで、説明文が `content/prompts/mcp/{サーバー}/` の instructions・ツールごとの YAML と、コードの docstring・`Field(description=...)` に分かれている。
規約『プロンプトファイル』は instructions とツールの description を別のファイルにし、テンプレート『MCP サーバーの定義』もその id を前提にしているため、各リポジトリの移行より先に knowledge のこの 2 つとスキーマを修正する。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | スキーマ・規約・テンプレート・雛形の計画書 |
| [反映作業](./反映作業/index.yaml) | 10 のリポジトリへの移行の Issue の起票と、似た Issue への参照の追記 |
