"""10 のリポジトリに、題名が移行の Issue の open の Issue があり、本文の依存に起点 Issue が載っているかを確認する。"""

import sys

sys.dont_write_bytecode = True

import json
import subprocess
from pathlib import Path

OWNER = "shuhei1101"
ORIGIN = "shuhei1101/knowledge#608"
DATA = Path(__file__).resolve().parent / "対象.json"


def main() -> int:
    """リポジトリごとに Issue を検索し、観測した URL を出す。"""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    failed = False
    for repo in data["rows"]:
        done = subprocess.run(
            ["gh", "issue", "list", "-R", f"{OWNER}/{repo}", "--state", "open", "--search",
             f"in:title {data['title']}", "--json", "title,url,body", "-L", "20"],
            capture_output=True, text=True, check=False,
        )
        if done.returncode != 0:
            print(f"{repo}: failed")
            print(done.stderr)
            failed = True
            continue
        hits = [i for i in json.loads(done.stdout) if i["title"] == data["title"] and ORIGIN in i["body"]]
        if not hits:
            print(f"{repo}: failed（該当する open の Issue が無い）")
            failed = True
            continue
        print(f"{repo}: ok（{hits[0]['url']}）")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
