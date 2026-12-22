# scripts の結合テストで、XDG_CACHE_HOME を差し替えても uv のキャッシュの場所が変わらないようにする

## 概要

開発者が、`UV_CACHE_DIR` を設定していない手元の環境でも、`tests/integration/scripts/` の結合テストを失敗なく実行できるようにする。

## 背景

[Issue #727](https://github.com/shuhei1101/knowledge/issues/727) の要望。
索引のキャッシュを書き込めない場合のテスト（[#673](https://github.com/shuhei1101/knowledge/pull/673) で追加）が `XDG_CACHE_HOME` を差し替えると、uv も同じ場所をキャッシュに使用し、検査のスクリプトを起動する前に失敗する。
[#725](https://github.com/shuhei1101/knowledge/pull/725) の結合テストを手元で実行した際に見つけた。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | サブシステム「検査と変換のスクリプト」の計画書 |
