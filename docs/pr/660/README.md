# test.yml で全ての文書の検査が npx で取得する mdmark をキャッシュし、バージョンを固定しない依存のキーの決め方を規約に入れる

## 概要

ランナーで回すテストの workflow で、全ての文書の検査が npx で取得する mdmark を Actions のキャッシュから復元し、結合テストの層の準備の時間を短くする。
バージョンを固定しない依存のキャッシュのキーの決め方を規約に入れる。

## 背景

[Issue #659](https://github.com/shuhei1101/knowledge/issues/659) の要望。
[#658](https://github.com/shuhei1101/knowledge/pull/658) は lockfile で固定した依存（uv のキャッシュ・uv が入れた Python・`scripts/lint/node_modules`）だけをキャッシュし、npx が取得する mdmark（`github:shuhei1101/mdmark#{MDMARK_REF}`）はスコープ外へ回した。
`MDMARK_REF` は [#427](https://github.com/shuhei1101/knowledge/issues/427)・[#442](https://github.com/shuhei1101/knowledge/issues/442) で `develop` にしてバージョンを固定しておらず、規約 [Git フックと CI で動かすもの](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/docs/rule/dev-hook-ci-scope.yaml) の `cache-01`（キーは依存を固定したファイルのハッシュ）に当てはまらない。
手元では、空の npm のキャッシュから `npx mdmark` を実行すると 52 秒、キャッシュが残った 2 回目は 6 秒だった（[#658 の CI の計画書](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/docs/pr/658/CI.mark.md) の `### npx が取得する mdmark`）。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と、バージョンを固定しない依存のキーの決め方の論点 |
| [文書](./文書.mark.md) | 規約・外部ライブラリの設計書の計画書 |
| [CI](./CI.mark.md) | knowledge の `test.yml` で npx の mdmark をキャッシュする計画書 |
| [反映作業](./反映作業/index.yaml) | マージの後に develop の `cache` のジョブが npx の mdmark のキャッシュを保存し、作業ブランチの 1 回目が復元できることを確認する作業 |
