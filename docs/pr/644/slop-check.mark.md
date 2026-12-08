# slop-check

## 照合の対象のツール（#640）

### 現状

<!-- table: {"kind": "data"} -->

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [plugins/slop-check/hooks/post-tool-use/slop_check.py](https://github.com/shuhei1101/knowledge/blob/2893009bea0059a24826e894e04de240aca26e5b/plugins/slop-check/hooks/post-tool-use/slop_check.py#L38) | `MCP_TOOLS` がサーバーを見分ける単語ごとに対象のツール名を列挙し、照合する中身は `EXCLUDED_KEYS` を除いた文字列の引数から取り出す | ai-monitor の列挙に実在しない 2 件が残り、`update_notice_row`・`update_body_if_unchanged`・`register_feedback` などが無い。mindstella の `add`・`batch`・`update` は実在しない |
| 実装 | [plugins/slop-check/hooks/hooks.json](https://github.com/shuhei1101/knowledge/blob/2893009bea0059a24826e894e04de240aca26e5b/plugins/slop-check/hooks/hooks.json) | PostToolUse の matcher は `mcp__.*` | 対象を絞っているのは `MCP_TOOLS` だけ |
| 設計書 | [IF-148-1](id:IF-148-1) | 書き込んだ中身の照合のインターフェース定義の「対象のツール」 | ツール名を列挙している |
| 設計書 | [MOD-148-2](id:MOD-148-2) | `slop_check.py` のモジュール構成の `MCP_TOOLS` | ツール名を列挙している |
| 単体テスト | [tests/unit/slop-check/test_slop_check.py](https://github.com/shuhei1101/knowledge/blob/2893009bea0059a24826e894e04de240aca26e5b/tests/unit/slop-check/test_slop_check.py) | フックの関数の単体テスト | 対象の決め方に合わせて修正する |
| 結合テスト | [tests/integration/slop-check/test_slop_check.py](https://github.com/shuhei1101/knowledge/blob/2893009bea0059a24826e894e04de240aca26e5b/tests/integration/slop-check/test_slop_check.py) | フックを子プロセスで起動する結合テスト | 今のずれのツールの入力で照合されることを確認する |

<!-- /table -->

### 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| 照合の対象の決め方 | 他のリポジトリのツール名を列挙せず、相手のツールの増減に knowledge の修正なしで追随する決め方にする | 案 A（[IF-148-1](id:IF-148-1) の制約「対象のツール」。ツール名が読み取りの動詞で始まる MCP ツールだけを除く） |
| 照合する中身 | 今のとおり、`EXCLUDED_KEYS` と `_id` で終わるキーを除いた文字列の引数から取り出す | 変えない |
| テスト | `update_notice_row`・`update_body_if_unchanged`・`register_feedback` の入力が照合され、実在しないツール名に依存した分岐が残っていないことを確認する | 単体と結合の両方 |

| 案 | 内容 | メリット | デメリット |
| --- | --- | --- | --- |
| A | 全ての MCP のツールを対象にし、照合しないツール（読み取り専用の `search_docs`・`get_issue_or_pr` など、引数に検索語を持つもの）をツール名の接頭辞・単語の除外の一覧で除く | 書き込むツールが増えても追随する | 検索語の引数を持つ新規の読み取りのツールが増えると、除外の一覧へ追加するまで検索語を照合する。読み取りの動詞で始まらない書き込まないツール（`ask_chatgpt` の相談の文・`capture_screenshots` の `steps[].text`・`transition_phase` のラベル名など）も照合し、通知が出る |
| B | 全ての MCP のツールを対象にし、除外の一覧を持たず、引数に `EXCLUDED_KEYS` 以外の文字列が無いツールは照合しない | 一覧を持たない | 検索語を持つ読み取りのツールの検索語を照合し、通知が増える |

推奨: A

書き込むツールの追随（要望）を満たし、通知の誤りを読み取りのツールに限って抑えられる。除外の一覧は読み取りの動詞（`search_`・`get_`・`list_`・`read_` など）の接頭辞で持てば、個別のツール名の列挙にならない。

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| インターフェース定義設計 | `0f225c1..0aef629` | - |
| インターフェース定義設計 | `3ae27ff..517e012` | レビューの指摘の修正 |
| モジュール構成設計 | `f1a8ada..3cd2a98` | - |

## テスト結果

### 単体

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| `tests/unit/slop-check/test_slop_check.py` | 全実行 | 変更 | ✅ | Python 3.14・3.12 でそれぞれ 54 テスト pass<br>`テスト結果/20261208195741_531c709_単体テスト.log` |

### 結合テストの実行範囲

[検査と変換のスクリプト](検査と変換のスクリプト.mark.md) の `### 結合テストの実行範囲` の表に、`slop_check.py` の行を含めて記載した。

### 結合

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| `tests/integration/slop-check/test_slop_check.py` | 全実行 | 変更 | ✅ | 16 テスト pass。`test_normal_when_mcp_tool_not_read_verb` を新規追加した<br>`テスト結果/20261208200939_7d51b5e_結合テスト.log` |
