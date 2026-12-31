# slop-check

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json) | フックが参照する対応表のコピー | 更新対象 |
| 実装 | [plugins/slop-check/hooks/post-tool-use/slop_check.py](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/post-tool-use/slop_check.py) | 書き込んだ中身を照合するフック | 変更なし。複数の `ok` を「・」で連結し、`note` を括弧で添えて表示する |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| 対応表のコピー | `scripts/build_word_list.py` で再生成する | 手で編集しない |

## テスト結果

単体テスト・lint の結果と結合テストの実行範囲は、[文書](./文書.mark.md) の「テスト結果」に、全ての変更ファイルの分をまとめて記載している。

再生成したコピーでフックを起動し、次のとおり動作することを確認した（942f4ad0）。

| 書き込んだ中身 | 結果 |
| --- | --- |
| 要件の表の単語を含む文 | 11 行の全てに、意味ごとの置き換え先と選び方が表示される。「揃える」と「揃う」は別々の行になる |
| 「見た目を変更する」 | 通知されない |
| 「このファイルから見たパス」 | 「見る」の行が通知される |
| 「依存が揃えば着手する」 | 「揃う」の行のみが通知される |
| 「値を揃えれば」 | 「揃える」の行のみが通知される |
