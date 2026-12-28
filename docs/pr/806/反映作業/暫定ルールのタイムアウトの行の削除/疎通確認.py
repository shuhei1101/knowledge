"""対象のファイルを参照でき、バックアップの配置先へ書き込めるかを確認する。"""

import sys

sys.dont_write_bytecode = True

import os

from common import BACKUP_DIR, TARGET, fail

if not os.access(TARGET, os.R_OK | os.W_OK):
    fail("対象のファイル", f"{TARGET} を読み書きできません")
print("対象のファイル: ok")
if not os.access(BACKUP_DIR, os.W_OK):
    fail("バックアップの配置先", f"{BACKUP_DIR} へ書き込めません")
print("バックアップの配置先: ok")
