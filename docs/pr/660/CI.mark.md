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
| npx の mdmark のキャッシュ | `test` のジョブの `layer: integration` のときと `cache` のジョブで、npm のキャッシュのフォルダを `actions/cache` で保存・復元する | キーは [要件](./要件.mark.md) の論点で決める。キャッシュするフォルダ（`~/.npm/_npx` だけか `~/.npm` 全体か）は、インターフェース定義設計で 2 回目の所要時間を比べて決める |
| キャッシュの作成 | `cache` のジョブで、全ての文書の検査と同じ `npx -y github:shuhei1101/mdmark#{MDMARK_REF}` を 1 回実行して mdmark を取得する | `--help` など点検をしない引数で起動し、テストを回さない |
| インターフェース定義 | IF-352-1 の `constraints`・`overall_flow`・`flows`・`side_effects` に、npx の mdmark のキャッシュの復元と作成を追加する | 全ての文書の検査の workflow の突き合わせに合格させる |
| E2E テスト | `tests/e2e/workflow/test_test_yml.py` の `STEPS` と既存のテストの step の並びに、追加した step を加える | テスト実行方法の TL-6 |

## テスト結果

未実施
