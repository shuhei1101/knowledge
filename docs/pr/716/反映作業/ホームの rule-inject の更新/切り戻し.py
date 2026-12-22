"""退避した登録の一覧から、ホームのプロジェクトの登録だけを元へ戻す。"""

import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import registration as reg  # noqa: E402

backups = sorted(reg.INSTALLED.parent.glob(f"{reg.INSTALLED.name}.bak-*-knowledge-716"))
if not backups:
    print("退避したファイル: failed")
    sys.exit(1)
saved = json.loads(backups[0].read_text(encoding="utf-8"))["plugins"][reg.PLUGIN]
old = next(entry for entry in saved if reg.is_home_project(entry))
if not Path(old["installPath"]).is_dir():
    print("元のバージョンのフォルダ: failed")
    print(old["installPath"])
    sys.exit(1)
print("退避したファイル: ok")

# ほかのプラグインの登録は、今の値のまま残す
data = json.loads(reg.INSTALLED.read_text(encoding="utf-8"))
data["plugins"][reg.PLUGIN] = [old if reg.is_home_project(entry) else entry for entry in data["plugins"][reg.PLUGIN]]
staged = reg.INSTALLED.with_name(f"{reg.INSTALLED.name}.tmp-knowledge-716")
staged.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
os.replace(staged, reg.INSTALLED)
print("登録の書き戻し: changed")
