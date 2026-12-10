# test.yml の uv が使用する Python のキャッシュを実際の入れ先で保存するように修正する

## 概要

knowledge の `.github/workflows/test.yml` の step「Python のキャッシュを復元する」が、uv が使用する Python を保存・復元するように修正する。

## 背景

[Issue #661](https://github.com/shuhei1101/knowledge/issues/661) の要望。
[#658](https://github.com/shuhei1101/knowledge/pull/658) で追加した step「Python のキャッシュを復元する」（`test`・`cache` の両ジョブ）は `~/.local/share/uv/python` をキャッシュするが、[#660](https://github.com/shuhei1101/knowledge/pull/660) のランナーでの確認（[実行 48625551902](https://github.com/shuhei1101/knowledge/actions/runs/48625551902)・`layer: integration`）で、Post の step が `Path Validation Error` を出してキャッシュを保存しなかった。
インターフェース定義 [テストの全件実行のワークフロー](https://github.com/shuhei1101/knowledge/blob/f1c473a/docs/interface/IF-352-1.yml.yaml) の constraint「uv が入れた Python のキャッシュ」と、規約 [Git フックと CI で動かすもの](https://github.com/shuhei1101/knowledge/blob/f1c473a/docs/rule/dev-hook-ci-scope.yaml) の `cache-01` から外れている。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と、Python の入れ先の扱いの論点 |
| [CI](./CI.mark.md) | knowledge の `test.yml` の Python のキャッシュを修正する計画書 |
| [反映作業](./反映作業/index.yaml) | マージの後に develop の `cache` のジョブが Python のキャッシュを保存し、作業ブランチの 1 回目が復元できることを確認する作業 |
