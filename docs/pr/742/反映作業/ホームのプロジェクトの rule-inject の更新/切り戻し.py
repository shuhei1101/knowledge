"""ホームのプロジェクトの rule-inject の登録を、更新前の行へ戻す。"""

import sys

sys.dont_write_bytecode = True

import json
import os
from pathlib import Path

import common

if not common.BACKUP.is_file():
    print("登録のバックアップ: failed")
    raise SystemExit(1)
before = common.find_entry(json.loads(common.BACKUP.read_text(encoding="utf-8")))
if before is None or not Path(before["installPath"]).is_dir():
    print("更新前のプラグイン: failed")
    raise SystemExit(1)
print("更新前のプラグイン: ok")

# 他のプラグインの登録は、更新の後に変わっていても維持する
data = json.loads(common.INSTALLED.read_text(encoding="utf-8"))
entry = common.find_entry(data)
if entry is None:
    print("登録の書き戻し: failed")
    raise SystemExit(1)
if entry == before:
    print("登録の書き戻し: skipped")
    raise SystemExit(0)
entry.clear()
entry.update(before)
new = common.INSTALLED.with_name("installed_plugins.json.new-pr742")
new.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
os.replace(new, common.INSTALLED)
print(f"登録の書き戻し: changed（{before['gitCommitSha']}）")
