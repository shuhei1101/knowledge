# CI

## テストの全件実行の dev-docs（#645）

### 現状

<!-- table: {"kind": "data"} -->

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/2334fb22c6181a171fe8889dc6be8ec945ed2511/.github/workflows/test.yml#L51) | 「層の全件を回す」の単体・結合の層のコマンドが `--with` で commit `c07f4e5` の dev-docs を入れる | - |
| インターフェース定義 | [IF-352-1](id:IF-352-1) | テストの全件実行のワークフロー | コマンドはテスト実行方法の層から取り、dev-docs の commit は記載していない |

<!-- /table -->

### 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| `test.yml` | 単体・結合の層のコマンドの dev-docs の commit を `7c9bdabfd190a712425525654871ebb0e1e7aeb4` に上げる | テスト実行方法（TP-72-1）と同じ値にする |

## テスト結果

未実施
