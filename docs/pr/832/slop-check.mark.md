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

検査の結果と結合テストの実行範囲は、[文書](./文書.mark.md) の「テスト結果」に、全ての変更ファイルの分をまとめて記載する。

再生成したコピーでフックを起動し、次のとおり動作することを確認した（4e5261dd）。

| 書き込んだ中身 | 結果 |
| --- | --- |
| 「規約から外れている」「1 件も外れずに載っている」 | 「外れる」の行のみが通知され、違反・不一致・漏れの選び方が表示される |
| 「チェックを外した状態」 | 「外す」の行のみが通知され、選択の解除と未選択の選び方が表示される |
| 「ラベルを外すと対象から外れる」 | 「外す」と「外れる」が別々の行として通知される |
| 「フォーカスを外す」 | 「外す」の行のみが通知され、フォーカスの選び方が表示される |
| 「外れ値を集計する」「未選択の状態にする」 | 通知されない |
