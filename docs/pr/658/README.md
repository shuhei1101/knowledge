# ランナーで回すテストの workflow で依存とブラウザを lockfile のハッシュをキーにキャッシュし、develop でキャッシュを作る決まりを入れて knowledge の test.yml を従わせる

## 概要

ランナーで回すテストの workflow が、lockfile が変わっていない実行では依存とブラウザを入れ直さず、新規の作業ブランチの 1 回目から develop で作ったキャッシュを使用できるようにする決まりを規約・テンプレート・レビュー観点に入れ、knowledge 自身の `test.yml` をその決まりに従わせる。

## 背景

[Issue #657](https://github.com/shuhei1101/knowledge/issues/657) の要望。
テスト実行方法の `runner` の層を回す `.github/workflows/test.yml` は、使い捨てのランナーで毎回依存とブラウザを入れ直している。
Actions のキャッシュは作ったブランチと既定のブランチのものしか使用できないため、作業ブランチで作るだけでは新規の作業ブランチの 1 回目にキャッシュが無い。
規約 [Git フックと CI で動かすもの](https://github.com/shuhei1101/knowledge/blob/7a7b894e0bbcd47da56730b79e4ce9a681d2c598/docs/rule/dev-hook-ci-scope.yaml) は push で起動する CI を生成・配布に限っており、キャッシュを作るだけのジョブはどの行にも該当しない。
ほかの 6 つのリポジトリの `test.yml` の修正は、Issue の `## 関連` の各リポジトリの Issue で行う。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理 |
| [文書](./文書.mark.md) | 規約・テンプレート・レビュー観点・アーキテクチャ図・シナリオの計画書 |
| [CI](./CI.mark.md) | knowledge の `test.yml` のキャッシュ化と、develop でキャッシュを作る workflow の計画書 |
| [反映作業](./反映作業/index.yaml) | マージの後に develop のキャッシュを新規の作業ブランチの 1 回目が復元できることを確かめる作業 |
