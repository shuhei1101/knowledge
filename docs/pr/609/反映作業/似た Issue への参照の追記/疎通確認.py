"""追記する Issue 4 件に、読み取りだけでつながるかを確認する。"""

import sys

sys.dont_write_bytecode = True

import subprocess

OWNER = "shuhei1101"
TARGETS = [("ai-monitor", 3185), ("dev-docs", 309), ("mindstella", 656), ("knowledge", 608)]


def main() -> int:
    """Issue ごとに読み取り、結果の行を出す。"""
    failed = False
    for repo, number in TARGETS:
        done = subprocess.run(["gh", "issue", "view", str(number), "-R", f"{OWNER}/{repo}", "--json", "state"],
                              capture_output=True, text=True, check=False)
        if done.returncode != 0:
            print(f"{repo}#{number}: failed")
            print(done.stderr)
            failed = True
            continue
        print(f"{repo}#{number}: ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
