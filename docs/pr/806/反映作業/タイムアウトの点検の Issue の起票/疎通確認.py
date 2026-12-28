"""監視対象の全てのリポジトリに接続でき、確認ラベルがあるかを確認する。"""

import sys

sys.dont_write_bytecode = True

from urllib.parse import quote

from common import LABEL, CommandError, load_repos, read

failed = False
for repo in load_repos():
    try:
        read(["gh", "api", f"repos/{repo}/labels/{quote(LABEL)}"])
        print(f"{repo} のラベル {LABEL}: ok")
    except CommandError as error:
        failed = True
        print(f"{repo} のラベル {LABEL}: failed")
        print(error)
sys.exit(1 if failed else 0)
