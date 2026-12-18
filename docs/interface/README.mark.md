# interface

サブシステム境界の入出力と正常系・異常系のフロー

## 目次

<!-- table: {"kind": "data"} -->

| ページ | 概要 |
| --- | --- |
| [公開文書の配信のワークフロー](./IF-137-2.yml.yaml) | develop への push で公開の文書の HTML を作り、YAML が無いことを確認して GitHub Pages へ配信する |
| [テストの全件実行のワークフロー](./IF-352-1.yml.yaml) | 手動の起動で、選んだテスト層の全件を GitHub Actions のランナーで回し、ログを成果物に上げる |
| [Pages の成果物の作成](./IF-137-1.py.yaml) | 公開の文書のみを mdmark で 1 枚の HTML にまとめた、Pages の出力フォルダを作る CLI |
| [全ての文書の検査](./IF-72-3.py.yaml) | 全ての文書にスキーマの検査と文書の違反の検査を適用する CLI |
| [対応表のコピーの作成](./IF-148-2.py.yaml) | 原本である対応表の YAML から、フックが読み込む JSON のコピーを書き出す |
| [文書の Markdown への変換](./IF-72-2.py.yaml) | converters の約束で、文書 1 件を group の階層を見出しにした Markdown にする |
| [文書の違反の検査](./IF-72-1.py.yaml) | validators の約束で、文書 1 件の違反を配列で返却する |
| [設計書のテンプレートの生成](./IF-201-1.py.yaml) | 設計書のスキーマから、対応するテンプレート文書の items を組み立てて書き出す CLI |
| [書き込んだ中身の照合](./IF-148-1.py.yaml) | PostToolUse で書き込んだ中身を対応表で照合し、ヒットした単語を additionalContext で通知し、画面への表示を有効にした端末では systemMessage で画面に 1 行出す |
| [文体のルールのコピーの作成](./IF-685-2.py.yaml) | 規約『文章の書き方』にある文体ルールの項目から、SessionStart フックが読み込む JSON のコピーを書き出す |
| [文体のルールの注入](./IF-685-1.py.yaml) | SessionStart で、文体ルールのコピーから作った注入文を additionalContext で返却する |

<!-- /table -->
