# slop-check

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [plugins/slop-check/hooks/](https://github.com/shuhei1101/knowledge/tree/78e5eb42428ee21dc6f8c3f5d71bf0a6bc0b5f3b/plugins/slop-check/hooks) | PostToolUse・SessionStart のフック | `slop_check.py`・`inject_style_rules.py` のコメント・docstring が改名前の名前（対応表のコピー・文体のルールのコピーなど）を参照する |
| 実装 | `plugins/slop-check/files.yaml`・`tests/integration/slop-check/`・`tests/unit/slop-check/` | ファイルの行とテスト | 行の `name` とテストの docstring が改名前の名前を参照する |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| コメント・docstring | インターフェース定義（IF-148-*・IF-685-*）で改名した名前に合わせる | 振る舞いと、フックが読み込むファイルのパスは変えない |
| ファイルの行 | 行の `name` を改名する | - |

## テスト結果
