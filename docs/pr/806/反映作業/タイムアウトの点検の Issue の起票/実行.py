"""監視対象の全てのリポジトリへ、タイムアウトの点検の Issue を 1 件ずつ起票する。"""

import sys

sys.dont_write_bytecode = True

import json
import time

from common import ATTEMPTS, BODY, LABEL, TITLE, CommandError, fail, find_issues, find_merge, load_repos, run_once


def create(repo, since):
    """Issue を起票する。失敗した場合は、起票済みかを再判定してから再試行する。"""
    payload = json.dumps({"title": TITLE, "body": BODY, "labels": [LABEL]})
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return json.loads(run_once(["gh", "api", f"repos/{repo}/issues", "--input", "-"], payload))["html_url"]
        except CommandError:
            # 最後の試行も失敗した場合は、呼び出し元へ伝える
            if attempt == ATTEMPTS:
                raise
            time.sleep(attempt)
            created = find_issues(repo, since)
            # 応答のみが失敗し、起票は済んでいる場合は、再試行しない
            if created:
                return created[0]["html_url"]
    raise AssertionError


# 前提確認
if sys.argv[1:] not in ([], ["--dry-run"]):
    fail("前提確認", "引数は無しか --dry-run のみです")
dry_run = sys.argv[1:] == ["--dry-run"]
repos = load_repos()
if not 1 <= len(repos) <= 30:
    fail("前提確認", f"監視対象のリポジトリが {len(repos)} 件です（想定は 1〜30 件）")
try:
    merge = find_merge()
except CommandError as error:
    fail("前提確認", error)
if merge is None:
    print("対象のリポジトリ: " + " / ".join(repos))
    fail("前提確認", "knowledge の develop に、件名が (#806) で終わる commit がありません")
print("前提確認: ok")
since = merge[1]

# 計画（--dry-run もここを通る）と適用
for repo in repos:
    try:
        existing = find_issues(repo, since)
        if existing:
            # 起票済み: 何もしない
            print(f"{repo} への起票: skipped（{existing[0]['html_url']}）")
        elif dry_run:
            # 未起票で dry-run: 計画のみを出す
            print(f"{repo} への起票: changed")
        else:
            # 未起票で本番: 起票する
            print(f"{repo} への起票: changed（{create(repo, since)}）")
    except CommandError as error:
        fail(f"{repo} への起票", error)
