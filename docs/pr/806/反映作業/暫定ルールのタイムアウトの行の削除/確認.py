"""対象の行が無く、ほかの行がバックアップと一致するかを確認する。"""

import sys

sys.dont_write_bytecode = True

from common import TARGET, fail, find_rows, latest_backup, remove_row

now = TARGET.read_text(encoding="utf-8")
if find_rows(now):
    fail("区分がタイムアウトの行", f"{TARGET} に残っています")
print("区分がタイムアウトの行: ok（無い）")
backup = latest_backup()
if backup is None:
    # 実行の前から行が無かった場合は、変更もバックアップも無い
    print("ほかの行: skipped（この作業のバックアップが無い）")
# 実行の後に、対象の行以外が変わっていないか
elif remove_row(backup.read_text(encoding="utf-8")) == now:
    print(f"ほかの行: ok（{backup.name} と一致）")
else:
    fail("ほかの行", f"{backup} と一致しません")
