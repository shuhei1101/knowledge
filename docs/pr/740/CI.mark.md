# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/develop/.github/workflows/test.yml) | テスト全件実行のワークフロー | 更新対象。コメント 2 か所が「ブランチ名でバージョンを固定しない」としている |
| 実装 | [scripts/mdmark_ref.sh](https://github.com/shuhei1101/knowledge/blob/develop/scripts/mdmark_ref.sh) | `MDMARK_REF` が指す commit の取得 | 変更しない。タグの指定に対応済み |
| ドキュメント | [docs/interface/IF-352-1.yml.yaml](https://docs.shuhdev.com/knowledge/docs/interface/IF-352-1.yml.yaml?rev=develop) | インターフェース定義 | 更新対象。`MDMARK_REF` をブランチ名とする補足がある |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| ワークフローのコメントと IF-352-1 の補足 | `MDMARK_REF` をタグとする説明に改める | - |
| mdmark のキャッシュのキー | 参照先の commit の SHA のまま変えない | タグの固定でも成立し、参照を上げると SHA が変わってキャッシュが作り直される |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| インターフェース定義設計 | `03766b8..44bfc02` | IF-352-1 |
| インターフェース定義設計 | `44bfc02..4e64737` | レビューの指摘の修正（IF-352-1） |

## テスト結果

workflow の変更はコメントのみ。作業ブランチの workflow をランナーで起動した結果は次のとおり。

| 入力 | 結果 | 実行 |
| --- | --- | --- |
| `layer=unit` | ✓ | [51035109589](https://github.com/shuhei1101/knowledge/actions/runs/51035109589) |
| `layer=integration` | ✓ | [51037383828](https://github.com/shuhei1101/knowledge/actions/runs/51037383828) |

`scripts/mdmark_ref.sh` を手元で実行し、`ref=v0.16.0` と、タグが指す commit `8b2101739d7106c5531804e08a91410eeb53c274` の取得を確認した。
