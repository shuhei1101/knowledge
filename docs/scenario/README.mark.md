# scenario

複合・単一ユースケースの正常・異常シナリオ

## 目次

<!-- table: {"kind": "data"} -->

| ページ | 概要 |
| --- | --- |
| [エージェントが knowledge の文書を書き込む](./SC-72-5.yaml) | `write_docs` で検査のスクリプトに合格した文書のみを書き込む |
| [エージェントが knowledge の文書を検索・取得する](./SC-72-4.yaml) | `search_docs` に `source: knowledge` を指定して文書を検索・取得する |
| [エージェントが書き込んだ中身の AI slop 単語を通知される](./SC-148-1.yaml) | 書き込むツールの中身を slop-check が対応表で照合し、書き込みを止めずに NG と OK の単語を通知して、画面表示を有効にした端末では検知した単語を画面に 1 行で表示する |
| [エージェントがセッション開始時に文体ルールを注入される](./SC-685-1.yaml) | セッションの開始・再開・クリア・圧縮の後に、slop-check が文体の 5 ルールを `additionalContext` でエージェントへ注入する |
| [利用者が GitHub Pages で knowledge の公開文書を参照する](./SC-137-1.yaml) | develop へのマージで公開の文書のみを HTML にして Pages へ配信し、ブラウザで参照する |
| [利用者が project-index に knowledge を登録する](./SC-72-2.yaml) | `/project-index:setup` の点検に合格したら `sources[]` に knowledge を登録する |
| [利用者が画面で knowledge の文書を参照する](./SC-72-3.yaml) | dev-docs の画面で `nav` から文書を開いて参照する |
| [開発者がスキーマから設計書のテンプレートを生成する](./SC-201-1.yaml) | 生成のコマンドで、設計書テンプレートの本文をスキーマから書き出す |
| [開発者が文書の違反を検査する](./SC-72-6.yaml) | 全文書の検査をコマンドで実行し、全ての文書にスキーマ検査と検査スクリプトを適用する |
| [利用者が端末に knowledge を導入して規約を参照する](./SC-72-1.yaml) | project-index への登録から、dev-docs の画面と MCP での検索・取得まで |
| [開発者がランナーでテスト層の全件を実行する](./SC-352-1.yaml) | `run_runner` で GitHub Actions のランナーにテスト層の全件を回させ、手元でログと合否を受け取る |
| [エージェントが knowledge へ直コミットを許可した種類の文書を書き込む](./SC-536-1.yaml) | `write_docs`・`delete_docs` の `commit` で、検査に合格した、直コミットを許可した種類の文書を配信元 `knowledge` の develop へ直コミットする |

<!-- /table -->
