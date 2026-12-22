"""ホームのプロジェクトに登録された rule-inject を、最新のバージョンへ更新する。"""

import os
import shutil
import subprocess
import sys
from datetime import datetime

sys.dont_write_bytecode = True

import registration as reg  # noqa: E402

COMMAND = ["claude", "plugin", "update", reg.PLUGIN, "--scope", "project"]
# スクリプトを起動するコマンドの待ちの上限 300 秒から、余裕 50% を引いた値
UPDATE_TIMEOUT_SECONDS = 200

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
updated = subprocess.run(
    COMMAND,
    cwd=reg.PROJECT_DIR,
    env={**os.environ, "CLAUDE_CONFIG_DIR": str(reg.CONFIG_DIR)},
    capture_output=True,
    text=True,
    timeout=UPDATE_TIMEOUT_SECONDS,
    check=False,
)
if updated.returncode != 0:
    print("プラグインの更新: failed")
    print(" ".join(COMMAND))
    print(updated.stdout + updated.stderr)
    sys.exit(1)
print(updated.stdout.strip())
print("プラグインの更新: changed")
