# 規約スキーマの項目を見出しと本文で描く指定・共通観点 aspect-review-common-21 の見直し・LICENSE の追加・repository description の統一

## 概要

変換スクリプトを持たない配信元でも、dev-docs の既定の変換で規約の項目を名前の見出しと本文で表示できるようにする。
あわせて、レビューの共通観点 aspect-review-common-21 を見直し、knowledge の LICENSE と README の `## ライセンス` を追加し、GitHub の repository description を README の一言にそろえる。

## 背景

[Issue #712](https://github.com/shuhei1101/knowledge/issues/712) は、次の 4 件の束。

| Issue | 背景 |
| --- | --- |
| [#706](https://github.com/shuhei1101/knowledge/issues/706) | mindstella の開発ドキュメント画面で、規約ページの項目が表で表示され、`body` の Markdown が描かれない（[shuhei1101/mindstella#887](https://github.com/shuhei1101/mindstella/issues/887)）。描き方をスキーマ 1 か所に持たせる案は [shuhei1101/mindstella#906 の確認事項](https://github.com/shuhei1101/mindstella/pull/906#discussion_r4976399259) で決定済み |
| [#702](https://github.com/shuhei1101/knowledge/issues/702) | 観点 aspect-review-common-21（用語と文体）を直コミット [b936bda](https://github.com/shuhei1101/knowledge/commit/b936bda11ef11f2b371beff5225a78b503189d8d) で追加し、aspect-review-common-09 との重なりと確認範囲を見直していない。前提の [#687](https://github.com/shuhei1101/knowledge/issues/687) は [PR #710](https://github.com/shuhei1101/knowledge/pull/710) で完了した |
| [#708](https://github.com/shuhei1101/knowledge/issues/708) | 公開リポジトリだが `LICENSE` が無い。[PR #707](https://github.com/shuhei1101/knowledge/pull/707) で修正した README は、ライセンスが未決定のため `## ライセンス` を省いた（[確認事項](https://github.com/shuhei1101/knowledge/pull/707#discussion_r4983030385)） |
| [#709](https://github.com/shuhei1101/knowledge/issues/709) | [PR #707](https://github.com/shuhei1101/knowledge/pull/707) で README の一言を変えたが、repository description は更新前の文言のまま（[確認事項](https://github.com/shuhei1101/knowledge/pull/707#discussion_r4983031185)） |

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 規約スキーマ・チェックシートの計画書 |
| [反映作業](./反映作業/index.yaml) | リポジトリの変更だけでは完結しない作業の一覧 |
