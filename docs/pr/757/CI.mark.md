# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| テスト | [tests/e2e/workflow/conftest.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/conftest.py) | workflow の E2E テストで共通に使用する fixture | `_POLL_SEC` は計算値 19 秒で、`gh run watch` の `--interval` と待ち直しの `sleep` に使用する。更新対象 |
| テスト | [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/develop/tests/e2e/workflow/test_test_yml.py) | テスト全件実行のワークフローの E2E テスト | `conftest.py` の fixture を使用する。変更しない |
| スキーマ | [schemas/design/test_procedure.schema.yaml](https://github.com/shuhei1101/knowledge/blob/develop/schemas/design/test_procedure.schema.yaml) | テスト実行方法のスキーマ | `examples` の `run_runner` は `--interval 30` を持つ。最新のタグ `design-schemas/v14.2.0` には入っていない |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| 待ち間隔 | `_POLL_SEC` を固定値 30 にする | ユーザーが指示した下限の 30 秒が、上限から導いた約 19 秒を上回るため、下限の値を採用する。規約・テスト実行方法の `--interval 30` と同じ値になる |
| 導出のコメント | 30 秒の根拠と、上限に収まる計算を記載する | 1 つの待ちは 1 時間に 3600 ÷ 30 × 3 = 360 回。同時に 7 つ待っても 2520 回で、5000 ×（1 − 0.2）= 4000 回に収まる |
| 導出にのみ使用する定数 | `_RATE_LIMIT_PER_HOUR`・`_SAFETY_RATIO`・`_CONCURRENT_WATCHERS`・`_CALLS_PER_POLL` と `import math` を削除する | 固定値にすると参照が無くなる |
| 待ちの上限 | `_WATCH_SEC` は変更しない | 45 分に対して 30 秒の間隔は十分に短い |
| スキーマのタグ | マージの後に、最新のタグのパッチを上げた `design-schemas/v*` のタグを作成する | `examples` の文言のみの変更で、検査の結果を変えない。[反映作業](./反映作業/index.yaml) に記載する |

## テスト結果

### 単体

なし

### 結合

未実行
