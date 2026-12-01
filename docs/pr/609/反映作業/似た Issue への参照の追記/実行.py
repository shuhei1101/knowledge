"""似た Issue 3 件へ各リポジトリの移行の Issue を参照するコメントを追記し、起点 Issue へ後続に着手できる旨をコメントする。"""

import sys

sys.dont_write_bytecode = True

import json
import subprocess
import time

OWNER = "shuhei1101"
TITLE = "MCP の instructions・ツールと引数の description を、knowledge の雛形で MCP ごとに 1 つの YAML に移す"
ORIGIN = ("knowledge", 608)
# 似た Issue と、参照させる移行の Issue のリポジトリ
SIMILAR = [("ai-monitor", 3185), ("dev-docs", 309), ("mindstella", 656)]
MIGRATION_REPOS = ["ai-monitor", "aituber", "claude-balancer", "dev-docs", "gui-support", "mdmark",
                   "mindstella", "observability", "project-index", "rule-inject"]
# 一時的な通信エラーの再試行の回数と間隔（秒）
RETRY_COUNT = 3
RETRY_INTERVAL_SEC = 5


def gh(args: list[str]) -> str:
    """gh を呼び、一時的な失敗は上限つきで再試行して標準出力を返却する。"""
    last = None
    for _ in range(RETRY_COUNT):
        done = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
        if done.returncode == 0:
            return done.stdout
        last = done
        time.sleep(RETRY_INTERVAL_SEC)
    print(f"gh {' '.join(args)}")
    print(last.stderr if last else "")
    raise RuntimeError("gh failed")


def migration_url(repo: str) -> str | None:
    """そのリポジトリの移行の Issue の URL を返却する（無ければ None）。"""
    out = gh(["issue", "list", "-R", f"{OWNER}/{repo}", "--state", "all", "--search", f"in:title {TITLE}",
              "--json", "title,url", "-L", "20"])
    return next((i["url"] for i in json.loads(out) if i["title"] == TITLE), None)


def has_comment(repo: str, number: int, marker: str) -> bool:
    """Issue の会話欄に marker を含むコメントがあるかを返却する。"""
    out = gh(["issue", "view", str(number), "-R", f"{OWNER}/{repo}", "--json", "comments"])
    return any(marker in c["body"] for c in json.loads(out)["comments"])


def apply_comment(repo: str, number: int, marker: str, body: str, dry_run: bool) -> str:
    """marker を含むコメントが無ければ追記し、結果を返却する。"""
    if has_comment(repo, number, marker):
        return "skipped"
    if dry_run:
        print(body)
        return "changed"
    gh(["issue", "comment", str(number), "-R", f"{OWNER}/{repo}", "--body", body])
    return "changed"


def main() -> int:
    """前提確認 → 計画 → 適用の順に追記する。"""
    dry_run = sys.argv[1:] == ["--dry-run"]
    # 前提確認
    if sys.argv[1:] not in ([], ["--dry-run"]):
        print("前提確認: failed")
        print(f"引数: {sys.argv[1:]}")
        return 1
    try:
        urls = {repo: migration_url(repo) for repo in MIGRATION_REPOS}
    except RuntimeError:
        print("前提確認: failed")
        return 1
    missing = [repo for repo, url in urls.items() if url is None]
    for repo in missing:
        print(f"{repo} の移行の Issue: missing")
    if missing and not dry_run:
        print("前提確認: failed")
        return 1
    print("前提確認: ok")

    failed = False
    for repo, number in SIMILAR:
        url = urls[repo] or f"{OWNER}/{repo} の移行の Issue（未起票）"
        body = (f"MCP の説明文を MCP ごとに 1 つの YAML に移す作業は、{url} で扱う。\n"
                f"knowledge のテンプレート『MCP のプロンプトファイル』（template-mcp-prompt）と "
                f"{OWNER}/knowledge#{ORIGIN[1]} を参照する。")
        try:
            result = apply_comment(repo, number, url, body, dry_run)
        except RuntimeError:
            result = "failed"
            failed = True
        print(f"{repo}#{number} への追記: {result}")

    marker = "後続の移行の Issue に着手できる"
    lines = "\n".join(f"- {urls[r] or f'{OWNER}/{r} の移行の Issue（未起票）'}" for r in MIGRATION_REPOS)
    body = f"knowledge の変更がタグに入り、{marker}。\n\n{lines}"
    try:
        result = apply_comment(ORIGIN[0], ORIGIN[1], marker, body, dry_run)
    except RuntimeError:
        result = "failed"
        failed = True
    print(f"{ORIGIN[0]}#{ORIGIN[1]} への追記: {result}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
