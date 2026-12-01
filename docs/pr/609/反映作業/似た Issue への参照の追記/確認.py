"""似た Issue 3 件の会話欄に、そのリポジトリの移行の Issue へのリンクを持つコメントがあるかを確認する。"""

import sys

sys.dont_write_bytecode = True

import json
import subprocess

OWNER = "shuhei1101"
TITLE = "MCP の instructions・ツールと引数の description を、knowledge の雛形で MCP ごとに 1 つの YAML に移す"
SIMILAR = [("ai-monitor", 3185), ("dev-docs", 309), ("mindstella", 656)]


def run(args: list[str]) -> str:
    """gh を呼び、標準出力を返却する。"""
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def main() -> int:
    """Issue ごとに観測した値を出す。"""
    failed = False
    for repo, number in SIMILAR:
        issues = json.loads(run(["issue", "list", "-R", f"{OWNER}/{repo}", "--state", "all", "--search",
                                 f"in:title {TITLE}", "--json", "title,url", "-L", "20"]))
        url = next((i["url"] for i in issues if i["title"] == TITLE), None)
        comments = json.loads(run(["issue", "view", str(number), "-R", f"{OWNER}/{repo}", "--json", "comments"]))
        if url and any(url in c["body"] for c in comments["comments"]):
            print(f"{repo}#{number}: ok（{url}）")
            continue
        print(f"{repo}#{number}: failed（移行の Issue {url} へのリンクが無い）")
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
