"""ホームのプロジェクトに登録された rule-inject を、最新のバージョンへ更新する。"""

import random
import shutil
import sys
import time
from datetime import datetime

sys.dont_write_bytecode = True

import registration as reg  # noqa: E402

COMMAND = ["claude", "plugin", "update", reg.PLUGIN, "--scope", "project"]
# 1 回の待ちの上限。コマンドの待ちの上限 300 秒から余裕 50% を除いた 200 秒に、
# 更新 3 回（150 秒）・間隔 2 回（最大 8 秒）・索引の読み取り 4 回（20 秒）の合計 178 秒が収まる値。
# 更新の実測は最大 1.03 秒
UPDATE_TIMEOUT_SECONDS = 50
MAX_ATTEMPTS = 3
# n 回目の失敗の後に待つ秒数は、2 の n 乗 + 0〜1 秒のジッター
BACKOFF_BASE_SECONDS = 2
MAX_JITTER_SECONDS = 1

# 前提確認
args = sys.argv[1:]
if args not in ([], ["--dry-run"]) or not reg.INSTALLED.is_file() or not reg.INDEX.is_file():
    print("前提確認: failed")
    sys.exit(1)
targets = [entry for entry in reg.load_entries() if reg.is_home_project(entry)]
if len(targets) != 1:
    print("前提確認: failed")
    print(f"ホームのプロジェクトの登録が {len(targets)} 件あります（想定は 1 件）")
    sys.exit(1)
print("前提確認: ok")

# 計画（--dry-run もここを通る）
target = targets[0]
readable, detail = reg.read_index(target)
if readable:
    print(f"{reg.label(target)}: {detail}")
    print("プラグインの更新: skipped")
    sys.exit(0)
print(f"{reg.label(target)}: missing（{detail}）")
print(f"実行するコマンド（{reg.PROJECT_DIR} で実行）: {' '.join(COMMAND)}")
if args == ["--dry-run"]:
    print("プラグインの更新: changed")
    sys.exit(0)

# 適用（退避 → 更新）
backup = reg.INSTALLED.with_name(f"{reg.INSTALLED.name}.bak-{datetime.now():%Y%m%d-%H%M%S}-knowledge-716")
shutil.copy2(reg.INSTALLED, backup)
print(f"登録の一覧の退避: changed（{backup}）")
output = ""
for attempt in range(1, MAX_ATTEMPTS + 1):
    _, output = reg.run_command(
        COMMAND,
        timeout=UPDATE_TIMEOUT_SECONDS,
        cwd=reg.PROJECT_DIR,
        env={"CLAUDE_CONFIG_DIR": str(reg.CONFIG_DIR)},
    )
    # 適用済みかは、コマンドの結果ではなく、更新後の登録で索引を読めるかで判定する
    current = next(entry for entry in reg.load_entries() if reg.is_home_project(entry))
    readable, detail = reg.read_index(current)
    if readable:
        print(output)
        print(f"{reg.label(current)}: {detail}")
        print("プラグインの更新: changed")
        sys.exit(0)
    # 上限に達していなければ、間隔を空けて再試行する
    if attempt < MAX_ATTEMPTS:
        time.sleep(BACKOFF_BASE_SECONDS**attempt + random.uniform(0, MAX_JITTER_SECONDS))
print("プラグインの更新: failed")
print(f"{MAX_ATTEMPTS} 回実行しましたが、更新後の登録で索引を読めません（{reg.label(current)}: {detail}）")
print(" ".join(COMMAND))
print(output)
sys.exit(1)
