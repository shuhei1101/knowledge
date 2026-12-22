"""knowledge の `write_api_kinds` へ `docs_folder` を元の位置に戻す。"""

import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True

from common import BACKUP_NAME, KIND, SETTINGS, find_kind, kinds_range  # noqa: E402

if not BACKUP_NAME.exists():
    print("退避したファイル: failed")
    sys.exit(1)
lines = SETTINGS.read_text(encoding="utf-8").splitlines(keepends=True)
if find_kind(lines):
    print("docs_folder の復元: skipped")
    sys.exit(0)
# 退避の後に入ったほかの変更を残すため、docs_folder の行のみを戻す
old = BACKUP_NAME.read_text(encoding="utf-8").splitlines(keepends=True)
offset = find_kind(old)[0] - kinds_range(old)[0]
first, last, indent = kinds_range(lines)
lines.insert(min(first + offset, last), f"{indent}- {KIND}\n")
handle, temporary = tempfile.mkstemp(dir=SETTINGS.parent)
with os.fdopen(handle, "w", encoding="utf-8") as file:
    file.writelines(lines)
shutil.copymode(SETTINGS, temporary)
os.replace(temporary, SETTINGS)
print("docs_folder の復元: changed")
