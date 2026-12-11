# CI

## 現状

<!-- table: {"kind": "data"} -->

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| ワークフロー | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/de39e68a631f77521d75e54b8f6ceb2144f234c7/.github/workflows/test.yml#L96-L99) | 単体・結合の層と、依存のキャッシュ（166 行目）のコマンドの `--with` が dev-docs を `7c9bdab` で固定する | - |

<!-- /table -->

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| `test.yml` | 3 つのコマンドの dev-docs の commit を `d3e851ae4a23d97723e3c1026a9634c117a7a9e7` に上げる | テスト実行方法（TP-72-1）と同じ値にする |
