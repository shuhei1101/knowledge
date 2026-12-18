# slop-check

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| ドキュメント | [docs/scenario/SC-148-1.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/scenario/SC-148-1.yaml) | エージェントが書き込んだ中身の AI slop の単語を通知される | PostToolUse の照合のみ。今回は対応表の行の追加で、シナリオの記述は変わらない |
| ドキュメント | [docs/interface/IF-148-1.py.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/interface/IF-148-1.py.yaml) | 書き込んだ中身の照合 | 変更しない |
| ドキュメント | [docs/interface/IF-148-2.py.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/interface/IF-148-2.py.yaml) | 対応表のコピーの作成 | 文体のルールのコピーの作成を同じ構成で加える。この定義を広げるか、別の定義を新設するかはインターフェース定義設計で決める |
| ドキュメント | [docs/module/MOD-148-1.yaml](https://github.com/shuhei1101/knowledge/blob/develop/docs/module/MOD-148-1.yaml) | slop-check / hooks | PostToolUse のフックのみを記載している |
| 実装 | [plugins/slop-check/hooks/hooks.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/hooks.json) | フックの登録 | `PostToolUse` の行のみ |
| 実装 | [plugins/slop-check/.claude-plugin/plugin.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/.claude-plugin/plugin.json) | プラグイン slop-check の定義 | 説明が書き込み後の通知のみ |
| 実装 | [.claude-plugin/marketplace.json](https://github.com/shuhei1101/knowledge/blob/develop/.claude-plugin/marketplace.json) | マーケットプレイスの定義 | slop-check の説明が書き込み後の通知のみ |
| 実装 | [plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json](https://github.com/shuhei1101/knowledge/blob/develop/plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json) | 対応表のコピー | 対応表に行を追加した後に再作成する |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| シナリオ | 新規の単一ユースケース「エージェントがセッションの開始時に文体のルールを注入される」を作る。利用者がプラグインを導入した状態から、開始・再開・圧縮の後にエージェントへ 5 ルールが渡るまでを記載する | 配布物のフックの登録を変えるため、利用者の入れ方で入れて起動する流れを含める |
| インターフェース定義 | SessionStart の入力を受け、文体のルールのコピーの `text` を `hookSpecificOutput.additionalContext` で返却するフック「文体のルールの注入」（IF-685-1）を新規に定義する。コピーを読み込めない場合は何も返却せず、終了コード 0 で終わる | 注入文の本文はフックのスクリプトに持たず、コピーは「文体のルールのコピーの作成」（IF-685-2、検査と変換のスクリプトの計画書）が作る |
| モジュール構成 | `plugins/slop-check/hooks/session-start/` に Python の標準ライブラリのみの単一ファイルのスクリプトを配置し、`slop-check / hooks` の構成に加える | PostToolUse のフックと同じく `python3` で起動する |
| フックの登録 | `hooks.json` に `SessionStart` の行を追加する。PostToolUse の行は変えない | - |
| プラグインとマーケットプレイスの説明 | セッションの開始時に文体のルールを注入することを説明に加える | - |
| テスト | SessionStart のフックの単体テストと、子プロセスで起動する結合テストを追加する | 規約『V字モデル』の対応どおり |

注入する 5 ルールの原本は、規約『文章の書き方』の 5 ルールの項目にする。
「対応表のコピーの作成」と同じく生成のコマンドでフックが読み込むコピーを作り、全ての文書の検査で原本とコピーの一致を確認する。
原本が 1 か所になり、規約の修正時に注入文の修正漏れを検査で止められる（[レビューの指摘](https://github.com/shuhei1101/knowledge/pull/685#discussion_r4964605075) で確定）。

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| 単一ユースケース設計 | `20e2b8d..29978c6` | - |
| 単一ユースケース設計 | `740c536..04f9a77` | レビューの指摘の修正 |
| インターフェース定義設計 | `8c5a44d..0ee636f` | IF-685-1・IF-685-2 を新設し、IF-72-3 に文体のルールのコピーの一致を追加 |
| インターフェース定義設計 | `f0e5057..6a3a97e` | レビューの指摘の修正 |
| モジュール構成設計 | `f988581..573f738` | MOD-685-1 を新設し、MOD-148-1・LAY-72-1 にフックを追加 |
| モジュール構成設計 | `88de052..727d669` | レビューの指摘の修正 |

## テスト結果

### 単体

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| `tests/unit/slop-check/test_inject_style_rules.py` | 全実行 | 新規 | ✓ | Python 3.14・3.12 で実行。`テスト結果/20261218121250_cd8d28c_単体テスト.log` |
| `tests/unit/scripts/test_build_style_rules.py` | 全実行 | 新規 | ✓ | `テスト結果/20261218121250_cd8d28c_単体テスト.log` |
| [tests/unit/scripts/test_check_all.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/unit/scripts/test_check_all.py) | 全実行 | 変更 | ✓ | `check_style_rules_copy` の 3 件を追加。`テスト結果/20261218121250_cd8d28c_単体テスト.log` |
| `tests/unit` のそのほか | 全実行 | 実行のみ | ✓ | ランナー（`run_runner`）で 393 件・Python 3.12 で 63 件 pass。実装の前の Red は `テスト結果/20261218120812_4734ab0_単体テスト.log`（fail は実装が無いことによる `ModuleNotFoundError`・`AttributeError` のみ） |

lint（TL-1）は違反 0 件（`テスト結果/20261218121327_cd8d28c_lint.log`）。

### 結合テストの実行範囲

R7 の行は、結合テストが参照するリポジトリのファイル（`tests/integration/*/conftest.py` の `REPO_ROOT`・`_REPO`・`_ROOT` から読むスキーマ・テンプレート・`project-index.yaml`・フックの定義と、子プロセスで起動するスクリプトと、スクリプトが import するモジュール）を grep で調べて記載した。結合テストは一時フォルダの文書を使用するため、規約・ノウハウなどの文章のみの変更は参照されない。

| 変更したファイル | 結果 | 実行する結合テスト | 結合テストが無いエントリーポイント |
| --- | --- | --- | --- |
| `.claude-plugin/marketplace.json` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `CLAUDE.md` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `README.md` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/architecture/ARCH-72-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-design-change-impact.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-eval-aspect-coverage.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-major-release-test-review.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-as-is-design.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-bug-investigation.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-code-test.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-common.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-component.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-composite-uc-scenario.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-foundation.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-implemented-screen.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-interface-module.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-mock-html.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-poc.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-question-answer.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-related-docs.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-requirements.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-screen-list-transition.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/checksheet/checksheet-review-single-uc-scenario.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/decision-table/decision-table-alias-exclusion.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/decision-table/decision-table-dataflow.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/decision-table/decision-table-poc.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/dev-command/CMD-72-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/files.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-accuracy-evaluation.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-alias-registration.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-command-destination.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-config-location.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-eval-criterion-method.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-fallback.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-folder-content-type.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-integration-test-parallelism.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-integration-test-scope.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-interface-choice.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-log-level.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-mcp-hook-delivery.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-mock-necessity.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-nonfunctional-layer.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-presentation-choice.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-react-state-placement.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-related-link.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-repo-location.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-reuse-choice.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-rule-form-choice.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-scenario.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-screen-design-necessity.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-screen-state-retention.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-session-context-placement.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-short-text-overflow.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-sidebar-group-split.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-tag-attach.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-term-registration.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-test-location.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-timeout.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-word-choice.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/flowchart/flowchart-yaml-file-unit.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/guide/guide-setup-apply-rule-index.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/guide/guide-setup-docs-mcp.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/guide/guide-setup-import-rule-changes.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/guide/guide-setup-install-plugin.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/index.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/IF-137-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/IF-137-2.yml.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` | - |
| `docs/interface/IF-148-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/IF-148-2.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/IF-201-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/IF-352-1.yml.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/IF-574-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/IF-685-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/IF-685-2.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/IF-72-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/IF-72-2.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/IF-72-3.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/README.mark.md` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/interface/index.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-design-site-genre.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_knowledge_markdown.py` | - |
| `docs/knowhow/knowhow-dev-schema-typed-list.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-eval-case-pairwise.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-eval-error-analysis.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-eval-judge-bias.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-eval-judge-human-label.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-eval-regression.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-eval-rubric.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-eval-synthetic-cases.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-llm-idea-diversity-steps.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-llm-partial-regeneration-context.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-llm-plot-not-delegate.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-contradiction-check.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-delimit-tags.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-effort-not-temperature.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-few-shot.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-json-think-first.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-length-control.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-long-context-order.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-mirror-output-style.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-no-emphasis.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-persona-scope.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-positive-with-reason.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-reasoning-cot.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-self-check.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-prompt-single-turn-conditions.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-script-ensemble-convergence.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-script-ensemble-types.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-script-ensemble-weave.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-script-plot-branch-few.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-script-plot-but-therefore.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-script-plot-dialogue-last.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-script-plot-dilemma-check.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-script-pov-audience-knowledge.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-script-pov-one-per-scene.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-script-punchline-exit.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-script-tsukkomi-audience.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-video-breathing-idle.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-video-camerawork-shots.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-video-cut-in-reaction.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-video-light-source-match.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-video-location-move.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-video-thumbnail-planning.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/knowhow/knowhow-video-transition-choice.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/layout/LAY-72-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/LIB-137-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/LIB-176-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/LIB-176-2.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/LIB-176-3.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/LIB-574-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/LIB-658-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/LIB-658-2.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/LIB-673-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/LIB-72-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/LIB-72-2.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/LIB-72-3.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/library/index.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-137-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-148-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-148-2.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-148-3.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-176-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-201-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-376-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-574-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-685-1.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-685-2.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-72-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-72-2.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-72-4.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-72-5.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/MOD-72-6.py.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/README.mark.md` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/module/index.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/nonfunctional/NFR-72-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/README.md` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/confirmations.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/requirements.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/slop-check.mark.md` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/tasks.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/テスト結果/20261218115453_00987f9_全ての文書の検査.log` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/テスト結果/20261218115453_00987f9_単体テスト.log` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/テスト結果/20261218115453_00987f9_結合テスト.log` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/テスト結果/20261218115453_e13ee03_結合テスト_書き換え前.log` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/テスト結果/20261218120812_4734ab0_単体テスト.log` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/テスト結果/20261218121250_cd8d28c_単体テスト.log` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/テスト結果/20261218121327_cd8d28c_lint.log` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/テスト結果/20261218122248_2220cfd_結合テスト.log` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/テスト結果/20261218122531_2220cfd_lint.log` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/テスト結果/20261218123246_0044c21_全ての文書の検査.log` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/テスト結果/20261218123649_c23ab7d_全ての文書の検査.log` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/文書.mark.md` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/検査と変換のスクリプト.mark.md` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/685/要件.mark.md` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/pr/files.yml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/claude-common.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/claude-context-placement.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/claude-hook.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/claude-json.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/claude-mcp-docs-server.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/claude-mcp.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/claude-plugin.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/claude-rule-writing.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/claude-skills-usage.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/claude-subagent.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/convention-common-components.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/convention-design-style.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/convention-doc-presentation.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/convention-issue-presentation.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/convention-keep-existing-text.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/convention-project-name.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/convention-writing-style.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/decision-model-question-structure.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-branch-strategy.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-change-origin.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-coding-general.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-config-extensibility.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-config-preset.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-content-location.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-design-doc-purpose.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-design-patterns.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-design-principles.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-doc-tag-description.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-docs-navigation.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-document-management.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-estimate-points.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-filter-condition.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-folder-layout.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-hook-ci-scope.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-local-server.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-logging.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-multi-repo-api-contract.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-paid-api-execution.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-precheck.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-resource-values.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-rule-index-registration.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-tag-term-registration.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-user-confirmation.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-v-model.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-versioning.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-vscode-extension-distribution.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-working-directory.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/dev-yaml.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/doc-parts.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-components-custom-element.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-components-prefetch-catalog.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-core-buildless.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-core-server-rendering.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-css-comment.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-css-layers.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-css-nesting.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-html-comment.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-js-module-resolution.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-js-vanilla-ts.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-mobile.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-naming-css-class.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-naming-custom-element.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-shared-vendor.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/html-tooling-tsc.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/jinja2-template-writing.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/markdown-editing.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-action-ts.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-api-folder.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-auth-action.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-auth-client.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-auth-context.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-auth-schema.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-auth-setup.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-cache.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-client-ts.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-db-enum.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-db-helper-ts.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-db-history.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-db-id.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-db-migration.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-db-optimistic-lock.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-db-relation.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-db-timestamp.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-db-ts.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-drizzle-style.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-idempotency.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-instrumentation.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-local-yaml-dev-db.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-proxy.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-query-ts.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-rate-limit.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-route-ts.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-service-ts.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-backend-webhook.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-devops-deploy.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-404-tsx.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-app-folder.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-asset.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-detail-page-tsx.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-edit-page-tsx.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-endpoint.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-error-tsx.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-feature-folder.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-id-routing.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-list-page-tsx.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-pwa.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-route-file.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-route-group.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-seo.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-streaming.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-frontend-use-action-state.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-shared-env-var.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-shared-error-action-handler.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-shared-error-route-handler.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-shared-security.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/next-testing-specific.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/obs-browser-source.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/prompt-file.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-architecture-composition-root.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-architecture-dependency-management.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-architecture-design-principles.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-architecture-layout.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-architecture-refactoring-criteria.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-architecture-typescript-style.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-concurrency-async.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-concurrency-parallel.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-core-comment.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-core-decorator.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-core-language-rules.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-core-naming.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-core-style.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-core-type-hint.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-db-sqlalchemy.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-fastapi-application.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-fastapi-auth-error.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-fastapi-health-check.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-fastapi-route.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-fastapi-schema.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-llm-cost-cache.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-llm-exception-retry.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-llm-prompt-loader.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-llm-provider.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-llm-structured-output.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-packaging-pyproject.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-performance-cheatsheet.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-scripts-launcher-unix.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-scripts-launcher-windows.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-scripts-python-script.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-scripts-tkinter.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-shared-constant.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-shared-error-definition.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-shared-logger.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-shared-settings.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-shared-type-definition.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-testing-fixture.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-testing-layers.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-testing-mock.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-testing-pytest.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-testing-strategy.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/python-testing-workflow.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-component-autosave-indicator.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-component-catalog.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-component-confirm-dialog.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-component-dialog.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-component-empty-state.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-component-error-boundary.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-component-page-header.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-component-required-mark.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-component-screen-wrapper.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-component-suspense.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-component-tag-input.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-core-build.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-core-component-style.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-core-folder-structure.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-core-libraries.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-core-mantine-style.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-core-naming.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-data-api-client.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-data-mutation.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-data-query-client.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-data-query.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-devtools-lint-format.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-devtools-mcp-plugin.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-devtools-mock.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-devtools-storybook.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-form-autosave.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-form-component.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-form-hook.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-form-schema.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-keyboard-component.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-keyboard-shortcut.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-screen-detail.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-screen-edit.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-screen-list.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-shared-env-var.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-shared-error-class.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-shared-error-client-handler.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-shared-logger-implementation.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-shared-logger-tag.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-shared-security.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-state-effect.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-state-url-state.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/react-testing-unit.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/testing-core-e2e.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/testing-core-fixture.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/testing-core-strategy.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/typescript-core-comment.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/typescript-core-style.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/typescript-core-type-location.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/typescript-core-util.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-business-screen-elements.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-button-label.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-display-stability.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-distinctive-look.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-information-hierarchy.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-input-wording.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-keyboard.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-layout.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-mdmark-parts.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-no-iframe.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-operation-accessibility.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-screen-design-principles.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-screen-division.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-supported-browser.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-tag-filter.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/rule/ui-token.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/README.mark.md` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-137-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-148-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-201-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-352-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-536-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-574-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-685-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-72-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-72-2.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-72-3.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-72-4.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-72-5.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/SC-72-6.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/scenario/index.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/skill/text-review.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/template/markdown/agent-flow.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/agent.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/architecture.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/component.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/config.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/data.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/dev-command.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/eval-case.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/eval-case.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/eval-criterion.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/evaluation.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/external-api.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/external-library.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/files.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/glossary.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/human-escalation.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/interface.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/launch.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/launch.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/layout.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/llm-call.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/mcp-server.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/module.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/nonfunctional.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/review-checklist.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/screen-design.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/screen-design.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/state-transition.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/markdown/test-procedure.example.md` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-agent-flow.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-agent.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-architecture.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-checksheet.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-component.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-config.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-constant.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-container.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-data.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-dataflow.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-decision-table.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-design-policy.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-dev-command.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-er.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-eval-case.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-eval-criterion.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-evaluation.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-external-api.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-external-library.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-flowchart.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-getting-started.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-glossary.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-human-escalation.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-interface.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-knowhow.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-launch.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-layout.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-llm-call.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-mcp-prompt.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-mcp-server.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-module.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-nonfunctional.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-policy-1-purpose-constraint.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-policy-2-quality-goal.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-policy-3-keep-or-drop-feature.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-policy-4-structure.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-policy-5-risk-migration.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-policy-common.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-policy-risk-debt-list.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-project-claude.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-project-readme.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-reference.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-review-checklist.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-scenario.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-screen-design.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-setup-procedure.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-state-transition.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-test-fixture.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-test-procedure.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-viewpoint-uc-auth.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-viewpoint-uc-create.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-viewpoint-uc-delete.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-viewpoint-uc-detail.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-viewpoint-uc-download.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-viewpoint-uc-edit.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/template/template-viewpoint-uc-list.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `docs/terms.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/test-procedure/TP-72-1.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `docs/word-list/word-list-ai-slop.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_knowledge_markdown.py` | - |
| `files.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `plugins/slop-check/.claude-plugin/plugin.json` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `plugins/slop-check/files.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `plugins/slop-check/hooks/hooks.json` | R7（参照する結合テストを調べた） | `tests/integration/slop-check/` | - |
| `plugins/slop-check/hooks/post-tool-use/slop_check.py` | R7（参照する結合テストを調べた） | `tests/integration/slop-check/test_slop_check.py` | - |
| `plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json` | R7（参照する結合テストを調べた） | `tests/integration/slop-check/test_slop_check.py` `tests/integration/scripts/test_build_word_list.py` `tests/integration/scripts/test_check_all.py` | - |
| `plugins/slop-check/hooks/session-start/inject_style_rules.py` | R7（参照する結合テストを調べた） | `tests/integration/slop-check/test_style_rules.py` | - |
| `plugins/slop-check/hooks/session-start/writing-style-rules.json` | R7（参照する結合テストを調べた） | `tests/integration/slop-check/test_style_rules.py` | - |
| `plugins/slop-check/ruff.toml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `project-index.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `pyrightconfig.json` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `pytest.ini` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `ruff.toml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `rules.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `schemas/checksheet.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/decision-table.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/agent.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/agent_flow.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/architecture.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/common.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/component.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/config.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/data.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/dataflow.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/dev_command.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/er.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/eval_case.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/eval_criterion.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/evaluation.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/external_api.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/glossary.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/human_escalation.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/index.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/interface.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/launch.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/layout.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/library.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/llm_call.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/mcp_server.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/module.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/nonfunctional.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/review_checklist.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/scenario.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/screen.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/state_transition.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/design/test_procedure.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/files.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/flowchart.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/knowhow.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/knowledge-common.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/knowledge-files.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/meta.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/prompt.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/template.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/terms.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `schemas/word-list.schema.yaml` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `scripts/_common.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `scripts/_lint.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` `tests/integration/scripts/test_knowledge_checks.py` | - |
| `scripts/_workflow.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` | - |
| `scripts/build_markdown_templates.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_build_markdown_templates.py` `tests/integration/scripts/test_check_all.py` | - |
| `scripts/build_pages.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_build_pages.py` | - |
| `scripts/build_style_rules.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_build_style_rules.py` `tests/integration/scripts/test_check_all.py` | - |
| `scripts/build_style_rules.py.lock` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_build_style_rules.py` | - |
| `scripts/build_templates.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_build_templates.py` `tests/integration/scripts/test_check_all.py` | - |
| `scripts/build_word_list.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_build_word_list.py` `tests/integration/scripts/test_check_all.py` | - |
| `scripts/check_all.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_check_all.py` | - |
| `scripts/files.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `scripts/knowledge_checks.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_knowledge_checks.py` `tests/integration/scripts/test_check_all.py` | - |
| `scripts/knowledge_markdown.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/test_knowledge_markdown.py` `tests/integration/scripts/test_build_pages.py` | - |
| `scripts/mdmark_ref.sh` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `skills/files.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `skills/text-review/SKILL.md` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/e2e/workflow/conftest.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/e2e/workflow/test_test_yml.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/files.yaml` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/integration/scripts/conftest.py` | R7（参照する結合テストを調べた） | `tests/integration/scripts/` | - |
| `tests/integration/scripts/test_build_markdown_templates.py` | R2 | `tests/integration/scripts/test_build_markdown_templates.py` | - |
| `tests/integration/scripts/test_build_pages.py` | R2 | `tests/integration/scripts/test_build_pages.py` | - |
| `tests/integration/scripts/test_build_templates.py` | R2 | `tests/integration/scripts/test_build_templates.py` | - |
| `tests/integration/scripts/test_build_word_list.py` | R2 | `tests/integration/scripts/test_build_word_list.py` | - |
| `tests/integration/scripts/test_check_all.py` | R2 | `tests/integration/scripts/test_check_all.py` | - |
| `tests/integration/scripts/test_knowledge_checks.py` | R2 | `tests/integration/scripts/test_knowledge_checks.py` | - |
| `tests/integration/scripts/test_knowledge_markdown.py` | R2 | `tests/integration/scripts/test_knowledge_markdown.py` | - |
| `tests/integration/slop-check/conftest.py` | R7（参照する結合テストを調べた） | `tests/integration/slop-check/` | - |
| `tests/integration/slop-check/test_slop_check.py` | R2 | `tests/integration/slop-check/test_slop_check.py` | - |
| `tests/unit/scripts/conftest.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/scripts/test_build_markdown_templates.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/scripts/test_build_pages.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/scripts/test_build_style_rules.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/scripts/test_build_templates.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/scripts/test_build_word_list.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/scripts/test_check_all.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/scripts/test_common.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/scripts/test_knowledge_checks.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/scripts/test_knowledge_markdown.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/scripts/test_lint.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/scripts/test_workflow.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/slop-check/test_inject_style_rules.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/slop-check/test_slop_check.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/test_diagram_kinds.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/unit/test_meta_schema.py` | R7（参照する結合テストを調べた） | なし（結合テストが参照しない） | - |
| `tests/integration/slop-check/test_style_rules.py` | R2（作る予定。IF-685-1・IF-685-2 の `test_file`） | `tests/integration/slop-check/test_style_rules.py` | - |
| `tests/integration/scripts/test_build_style_rules.py` | R2（作る予定。IF-685-1・IF-685-2 の `test_file`） | `tests/integration/scripts/test_build_style_rules.py` | - |

### 結合

| ファイル | メソッド | 変更種別 | 結果 | 補足 |
| --- | --- | --- | --- | --- |
| `tests/integration/slop-check/test_style_rules.py` | 全実行 | 新規 | ✓ | `テスト結果/20261218122248_2220cfd_結合テスト.log` |
| `tests/integration/scripts/test_build_style_rules.py` | 全実行 | 新規 | ✓ | `テスト結果/20261218122248_2220cfd_結合テスト.log` |
| [tests/integration/scripts/test_check_all.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/integration/scripts/test_check_all.py) | 全実行 | 変更 | ✓ | `test_normal_when_style_rules_copy_stale` を追加。`テスト結果/20261218122248_2220cfd_結合テスト.log` |
| `tests/integration` のそのほか | 全実行 | 実行のみ | ✓ | 実行範囲の表の実行する結合テストが `tests/integration` の全ファイルのため、ランナー（`run_runner`）で全件を実行して 97 件 pass。手元で fail していた 2 件（uv のキャッシュの初回の出力・キャッシュの場所の差し替え）もランナーでは pass。`テスト結果/20261218122248_2220cfd_結合テスト.log` |

lint（TL-1）は違反 0 件（`テスト結果/20261218122531_2220cfd_lint.log`）。
全ての文書の検査は、`docs/pr/685/` の外を触る最後の commit（0044c21）で 463 件・違反 0 件（`テスト結果/20261218123246_0044c21_全ての文書の検査.log`）。
フォルダ構成 LAY-72-1 の修正（c23ab7d）の後も 463 件・違反 0 件（`テスト結果/20261218123649_c23ab7d_全ての文書の検査.log`）。
