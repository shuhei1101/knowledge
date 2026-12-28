"""利用者の CLAUDE.md の暫定ルールから、区分がタイムアウトの行を削除する。"""

import sys

sys.dont_write_bytecode = True

import difflib
import os
import shutil
import tempfile
from datetime import datetime

from common import BACKUP_DIR, ROW_CONDITION, SECTION, TARGET, fail, find_rows, is_merged, remove_row

# 前提確認
if sys.argv[1:] not in ([], ["--dry-run"]):
    fail("前提確認", "引数は無しか --dry-run のみです")
dry_run = sys.argv[1:] == ["--dry-run"]
before = TARGET.read_text(encoding="utf-8")
if f"\n{SECTION}\n" not in before:
    fail("前提確認", f"{TARGET} に {SECTION} がありません")
rows = find_rows(before)
if len(rows) > 1:
    fail("前提確認", f"区分がタイムアウトの行が {len(rows)} 件あります")
if rows and ROW_CONDITION not in before.splitlines()[rows[0]]:
    fail("前提確認", f"区分がタイムアウトの行の削除条件に『{ROW_CONDITION}』がありません")
if not is_merged():
    # マージの前は、dry-run のみ計画を出して続ける
    if not dry_run:
        fail("前提確認", "origin/develop に、件名が (#806) で終わる commit がありません")
    print("マージの commit: missing")
print("前提確認: ok")

# 計画（--dry-run もここを通る）
if not rows:
    print("行の削除: skipped")
    sys.exit(0)
after = remove_row(before)
sys.stdout.writelines(
    difflib.unified_diff(before.splitlines(True), after.splitlines(True), str(TARGET), str(TARGET), n=0)
)
if dry_run:
    print("行の削除: changed")
    sys.exit(0)

# 適用（一時ファイル → 検証 → 退避 → 置き換え）
real = TARGET.resolve()
with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=real.parent, prefix=".CLAUDE.md.", delete=False) as file:
    file.write(after)
if find_rows(open(file.name, encoding="utf-8").read()):
    os.unlink(file.name)
    fail("検証", "一時ファイルに対象の行が残っています")
print("検証: ok")
backup = BACKUP_DIR / f"CLAUDE.md.bak-{datetime.now():%Y%m%d-%H%M%S}-pr806"
shutil.copy2(real, backup)
if backup.read_text(encoding="utf-8") != before:
    os.unlink(file.name)
    fail("バックアップ", "取得の間に対象のファイルが変わりました")
print(f"バックアップ: changed（{backup}）")
shutil.copymode(real, file.name)
os.replace(file.name, real)
print("行の削除: changed")
