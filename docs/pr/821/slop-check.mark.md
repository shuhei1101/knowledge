# slop-check

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [plugins/slop-check/hooks/post-tool-use/slop_check.py](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/post-tool-use/slop_check.py) | 書き込んだ中身を照合するフック | コメントの追加 |
| ドキュメント | [plugins/slop-check/files.yaml](https://docs.shuhdev.com/knowledge/plugins/slop-check/files.yaml?rev=develop) | プラグインのファイルのメタデータ | MOD-148-1・MOD-148-2 への参照を持つ |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| 理由・制約のコメント | `uv` を使用しない理由を、フックの説明に追加する | Python 3.12 の下限は記載済み |
| 処理 | 変更しない | 既存の単体テスト・結合テストで回帰を確認する |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| モジュール構成設計 | `a5b36312..0f46e4fe` | 型・関数のシグネチャの追加と変更は無い |

## テスト結果

単体テスト・lint の結果と結合テストの実行範囲は、[検査と変換のスクリプト](./検査と変換のスクリプト.mark.md) の「テスト結果」に、全ての変更ファイルの分をまとめて記載している。
