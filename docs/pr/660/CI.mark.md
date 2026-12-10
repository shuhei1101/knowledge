# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/.github/workflows/test.yml) | テストの全件実行のワークフロー | uv のキャッシュ・uv が入れた Python・`scripts/lint/node_modules` をキャッシュし、npm のキャッシュ（`~/.npm`）は持たない |
| 実装 | [scripts/_lint.py](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/scripts/_lint.py) | `mdmark_npx_command` | `npx -y github:shuhei1101/mdmark#{MDMARK_REF}` を組み立てる。参照先は [scripts/_common.py](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/scripts/_common.py) の `MDMARK_REF`（`develop`） |
| インターフェース定義 | [IF-352-1](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/docs/interface/IF-352-1.yml.yaml) | テストの全件実行のワークフロー | `constraints` のキャッシュの行・`overall_flow`・`side_effects` に npx の mdmark が無い |
| テスト | [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/9fbbbcd1126f9b450eceddc61d8da68d6e653625/tests/e2e/workflow/test_test_yml.py) | IF-352-1 のフローごとの E2E テスト（層 TL-6） | `STEPS` に npx の mdmark のキャッシュの step が無い |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| npx の mdmark のキャッシュ | `test` のジョブの `layer: integration` のときと `cache` のジョブで、`MDMARK_REF` の参照先が指す commit を `git ls-remote` で取得し、`~/.npm/_npx` を OS・Node のメジャー・その commit の SHA をキーに `actions/cache` で保存・復元する。`restore-keys` は指定しない | キーの決め方は [要件](./要件.mark.md) の `### バージョンを固定しない依存のキャッシュのキー`。`~/.npm/_cacache` はキャッシュしない（手元の実測で `_npx` だけの復元が 5 秒、`_cacache` だけの復元が 44 秒） |
| キャッシュの作成 | `cache` のジョブで、復元できなかったときに全ての文書の検査と同じ `npx -y github:shuhei1101/mdmark#{MDMARK_REF}` を `--version` で 1 回実行して mdmark を取得する。develop への `push` の `paths` に `scripts/_common.py` を加える | `--help` は終了コード 1 を返すため `--version` にする |
| インターフェース定義 | IF-352-1 の `constraints`・`overall_flow`・`flows`・`side_effects` に、npx の mdmark のキャッシュの復元と作成を追加する | 全ての文書の検査の workflow の突き合わせに合格させる |
| E2E テスト | `tests/e2e/workflow/test_test_yml.py` の `STEPS` と既存のテストの step の並びに、追加した step を加え、`test_normal_when_cache_restored` で step「mdmark のキャッシュを復元する」のログに `Cache restored from key: mdmark-npx-` の行があることを確認する | テスト実行方法の TL-6。step のログは `gh run view --log` で取得する |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| インターフェース定義設計 | `176dc24..b9640eb` | - |
| インターフェース定義設計 | `0e64f2d..732692b` | レビューの指摘の修正（照合する ref の完全な名前・キャッシュの復元のフローの前提） |

## テスト結果

未実施
