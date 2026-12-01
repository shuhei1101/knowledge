"""起票に使用する GitHub の 10 のリポジトリと knowledge のリリースに、読み取りだけでつながるかを確認する。"""

import sys

sys.dont_write_bytecode = True

import json
import subprocess
from pathlib import Path

OWNER = "shuhei1101"
DATA = Path(__file__).resolve().parent / "対象.json"


def main() -> int:
    """リポジトリとラベルを読み取り、対象ごとに結果の行を出す。"""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    failed = False
    for repo in [*data["rows"], "knowledge"]:
        done = subprocess.run(
            ["gh", "label", "list", "-R", f"{OWNER}/{repo}", "-L", "200", "--json", "name"],
            capture_output=True, text=True, check=False,
        )
        if done.returncode != 0:
            print(f"{repo}: failed")
            print(done.stderr)
            failed = True
            continue
        names = {item["name"] for item in json.loads(done.stdout)}
        # 起票で付けるラベルがあるのは起票先だけ確認する
        if repo != "knowledge" and not {"type:refactor", "確認:task-planner"} <= names:
            print(f"{repo} のラベル: failed")
            failed = True
            continue
        print(f"{repo}: ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
