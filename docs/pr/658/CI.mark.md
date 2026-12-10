# CI

## 現状

| 分類 | ページ / ファイル | 概要 | 補足 |
| --- | --- | --- | --- |
| 実装 | [.github/workflows/test.yml](https://github.com/shuhei1101/knowledge/blob/7a7b894e0bbcd47da56730b79e4ce9a681d2c598/.github/workflows/test.yml) | テストの全件実行のワークフロー | `astral-sh/setup-uv` はキャッシュを持たず、`npm ci --prefix scripts/lint` を毎回実行する |
| インターフェース定義 | [IF-352-1](https://github.com/shuhei1101/knowledge/blob/7a7b894e0bbcd47da56730b79e4ce9a681d2c598/docs/interface/IF-352-1.yml.yaml) | テストの全件実行のワークフロー | 起動は `workflow_dispatch` だけ。使用する Action に `actions/cache` が無い |
| テスト | [tests/e2e/workflow/test_test_yml.py](https://github.com/shuhei1101/knowledge/blob/7a7b894e0bbcd47da56730b79e4ce9a681d2c598/tests/e2e/workflow/test_test_yml.py) | IF-352-1 のフローごとの E2E テスト（層 TL-6） | キャッシュの復元とキャッシュの作成のフローが無い |

## 変更方針

| 対象 | 方針 | 補足 |
| --- | --- | --- |
| Python の依存 | `setup-uv` の `enable-cache` を有効にして `prune-cache: false` を指定し、`cache-dependency-glob` を Python の依存のバージョンを固定したファイル（`test.yml`）にする。uv が入れた Python のフォルダ（`UV_PYTHON_INSTALL_DIR`）も `actions/cache` で同じキーでキャッシュする | `uv.lock` を持たないため。既定の `prune-cache: true` は保存の前に PyPI の wheel を削除し、uv が入れた Python は uv のキャッシュのフォルダの外に入る。実装の工程で prune 有り・無しの 2 回目の所要時間を測り、`## テスト結果` に記録する |
| lint の道具 | `scripts/lint/node_modules` を `actions/cache` で OS と `scripts/lint/package-lock.json` のハッシュをキーにキャッシュし、復元できたときは `npm ci` を飛ばす | - |
| キャッシュの作成 | develop への push で依存を固定したファイルが変わったときと、定期の起動（`cron: '0 18 * * 0,3'`）で、依存を入れてキャッシュを作るジョブを動かす | `test.yml` の `cache` のジョブ（[要件](./要件.mark.md) の案 A） |
| インターフェース定義 | IF-352-1 の起動の条件・`constraints`（使用する Action・ジョブの構成・キャッシュのキー）・フローに、キャッシュの復元と作成を追加する | 全ての文書の検査の workflow の突き合わせに合格させる |
| E2E テスト | `tests/e2e/workflow/test_test_yml.py` に、キャッシュを復元して入れ直しを飛ばすフローのテスト（`test_normal_when_cache_restored`）を追加し、既存のテストの step の並びに追加した step を加える | テスト実行方法の TL-6。キャッシュの作成のフローは `workflow_dispatch` で起動できないためテストを持たず、作業ブランチへの `push` を一時的に追加して確認する |

## 設計書の確定コミット

| 工程 | 範囲 | 補足 |
| --- | --- | --- |
| インターフェース定義設計 | `2eabc51..ef37f3e` | - |
| インターフェース定義設計 | `bd5de3d..63b34b3` | レビューの指摘の修正（定期の起動・結合テストの層のブランチ） |
| インターフェース定義設計 | `6a119d5..06d1539` | `cache` のジョブの `if` を mdmark の map が読める `github.event_name != 'workflow_dispatch'` に変更（`\|\|` を含むラベルを map が読めない） |

## テスト結果

なし
