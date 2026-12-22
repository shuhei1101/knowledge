"""ホームのプロジェクトの rule-inject が `commands` を読めるバージョンかを確認する。"""

import sys

sys.dont_write_bytecode = True

import common

commit = common.read_commit()
if commit is None or not common.is_supported(commit):
    print(f"rule-inject の commit: failed（{commit}）")
    raise SystemExit(1)
print(f"rule-inject の commit: ok（{commit}）")
