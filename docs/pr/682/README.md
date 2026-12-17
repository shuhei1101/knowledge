# basedpyright と ruff の設定を規約『スタイル』の型検査で止めるものにそろえる

## 概要

knowledge のスクリプト・テスト・slop-check のフックの型検査を、規約『スタイル』の型検査で止めるもの（流れ込む `Any`・理由の無い抑止・`@override` の無い上書き・到達しないコード・型スタブの無い import・bool の位置引数）で失敗させる。
既存の違反はベースラインと `per-file-ignores` に記録し、新しい違反だけで失敗させる。

## 背景

[Issue #678](https://github.com/shuhei1101/knowledge/issues/678) の要望。
規約『スタイル』（`python-core-style` の `any-detection-01`・`any-detection-02`）と『pyproject.toml 標準テンプレート』（`python-packaging-pyproject`）は [a777d2a](https://github.com/shuhei1101/knowledge/commit/a777d2ac850c9031a552cefba6325c6bc4e1116b) で basedpyright の 7 つの設定と ruff の `PGH003`・`FBT` を追加した。
knowledge 自身の `pyrightconfig.json`・`ruff.toml` は [#650](https://github.com/shuhei1101/knowledge/pull/650) で `reportExplicitAny` とベースラインの lock を入れた後、規約の更新に追随していない。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望と終了の条件・変更箇所の由来 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | 型検査・lint の設定、テストの引数の型、ベースラインの計画書 |
| [slop-check](./slop-check.mark.md) | 型検査・lint の対象に含まれる slop-check のフックの計画書 |
