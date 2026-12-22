# files.yaml に記載するファイルの判定を project-index の除外条件に合わせ、用語集に「project-index」「dev-docs」を登録する

## 概要

エージェントが規約のとおりに `files.yaml` を記載すると、project-index の検査でずれが残らないようにする。
あわせて、複数のリポジトリで使用するシステム名「project-index」「dev-docs」の意味を、用語集から参照できるようにする。

## 背景

[Issue #723](https://github.com/shuhei1101/knowledge/issues/723) の要望（[#719](https://github.com/shuhei1101/knowledge/issues/719)・[#720](https://github.com/shuhei1101/knowledge/issues/720) の束）。
規約『ドキュメント管理』の除外条件は [#116](https://github.com/shuhei1101/knowledge/pull/116) で記載した後、参照先の project-index の条件が変わっても修正されていない。
文書の配信は dev-docs から project-index へ移ったが、用語集・用語集のスキーマ・検査と変換のスクリプトのコメントに、主体を dev-docs とする記述が残っている。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | サブシステム「文書」の計画書 |
| [検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) | サブシステム「検査と変換のスクリプト」の計画書 |
