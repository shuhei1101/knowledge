"""削除した行を、バックアップから戻す。"""

import sys

sys.dont_write_bytecode = True

import os
import shutil
import tempfile

from common import SECTION, TARGET, fail, find_rows, latest_backup, remove_row

backup = latest_backup()
if backup is None:
    fail("バックアップ", "この作業が取得したバックアップがありません")
print(f"バックアップ: ok（{backup}）")
now = TARGET.read_text(encoding="utf-8")
if find_rows(now):
    print("行の書き戻し: skipped")
    sys.exit(0)
old = backup.read_text(encoding="utf-8")
if remove_row(old) == now:
    # 実行の直後のまま変わっていない場合は、全体を書き戻す
    restored = old
else:
    # ほかの行が変わっている場合は、対象の行のみを暫定ルールの表の末尾へ戻す
    row = old.splitlines(keepends=True)[find_rows(old)[0]]
    lines = now.splitlines(keepends=True)
    heads = [index for index, line in enumerate(lines) if line.rstrip() == SECTION]
    if not heads:
        fail("行の書き戻し", f"{TARGET} に {SECTION} がありません")
    last = None
    for index in range(heads[0] + 1, len(lines)):
        if lines[index].startswith("## "):
            break
        if lines[index].startswith("|"):
            last = index
    if last is None:
        fail("行の書き戻し", f"{SECTION} に表がありません")
    lines.insert(last + 1, row)
    restored = "".join(lines)
real = TARGET.resolve()
with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=real.parent, prefix=".CLAUDE.md.", delete=False) as file:
    file.write(restored)
shutil.copymode(real, file.name)
os.replace(file.name, real)
print("行の書き戻し: changed")
