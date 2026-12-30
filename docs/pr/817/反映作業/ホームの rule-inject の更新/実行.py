"""ホームのプロジェクトに登録された rule-inject を、最新のバージョンへ更新する。"""

import json
import random
import shutil
import sys
import time
from datetime import datetime

sys.dont_write_bytecode = True

import _common as common  # noqa: E402

COMMAND = ["claude", "plugin", "update", common.PLUGIN, "--scope", "project"]
# 1 回の更新の上限（秒）。取得元との通信を含むため、ネットワークの応答を待つ下限値にする。
# 3 回の更新・2 回の間隔（最大 8 秒）・4 回の索引の読み取りの合計は 228 秒で、コマンドの待ちの上限 600 秒に収まる
UPDATE_TIMEOUT_SECONDS = 60
MAX_ATTEMPTS = 3
# n 回目の失敗の後に待つ秒数は、2 の n 乗 + 0〜1 秒のジッター
BACKOFF_BASE_SECONDS = 2
MAX_JITTER_SECONDS = 1


def update() -> int:
    """登録の一覧のバックアップを取得してから更新し、終了コードを返却する。"""
    stamp = f"{datetime.now():%Y%m%d-%H%M%S}"
    backup = common.INSTALLED.with_name(
        f"{common.INSTALLED.name}.bak-{stamp}{common.BACKUP_SUFFIX}"
    )
    shutil.copy2(common.INSTALLED, backup)
    print(f"登録の一覧のバックアップ: changed（{backup}）")
    output = detail = name = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        _, output = common.run_command(
            COMMAND,
            timeout=UPDATE_TIMEOUT_SECONDS,
            cwd=common.PROJECT_DIR,
            env={"CLAUDE_CONFIG_DIR": str(common.CONFIG_DIR)},
        )
        # 適用済みかは、コマンドの結果ではなく、更新後の登録で索引を読み込めるかで判定する
        current = next(entry for entry in common.load_entries() if common.is_home_project(entry))
        name = common.label(current)
        readable, detail = common.read_index(current)
        if readable:
            # 切り戻しが、適用した登録のままかを照合するために記録する
            common.APPLIED.write_text(
                json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            print(output)
            print(f"{name}: ok（{detail}）")
            print("プラグインの更新: changed")
            print(f"適用した登録の記録: changed（{common.APPLIED}）")
            return 0
        # 上限に達していなければ、間隔を空けて再試行する
        if attempt < MAX_ATTEMPTS:
            time.sleep(BACKOFF_BASE_SECONDS**attempt + random.uniform(0, MAX_JITTER_SECONDS))
    print("プラグインの更新: failed")
    print(
        f"{MAX_ATTEMPTS} 回実行しましたが、更新後の登録で索引を読み込めません（{name}: {detail}）"
    )
    print(" ".join(COMMAND))
    print(output)
    return 1


def main() -> int:
    """前提を確認して計画を出力し、`--dry-run` でなければ更新する。"""
    args = sys.argv[1:]
    # 前提確認
    if (
        args not in ([], ["--dry-run"])
        or not common.INSTALLED.is_file()
        or not common.INDEX.is_file()
    ):
        print("前提確認: failed")
        return 1
    targets = [entry for entry in common.load_entries() if common.is_home_project(entry)]
    if len(targets) != 1:
        print("前提確認: failed")
        print(f"ホームのプロジェクトの登録が {len(targets)} 件あります（想定は 1 件）")
        return 1
    print("前提確認: ok")

    # 計画（--dry-run もここを通る）
    target = targets[0]
    readable, detail = common.read_index(target)
    if readable:
        print(f"{common.label(target)}: ok（{detail}）")
        print("プラグインの更新: skipped")
        return 0
    print(f"{common.label(target)}: missing（{detail}）")
    print(f"実行するコマンド（{common.PROJECT_DIR} で実行）: {' '.join(COMMAND)}")
    if args == ["--dry-run"]:
        print("プラグインの更新: changed")
        return 0
    return update()


if __name__ == "__main__":
    sys.exit(main())
